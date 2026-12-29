import * as THREE from 'three';

export interface PBRSet {
  map: THREE.Texture;
  normalMap: THREE.Texture;
  roughnessMap: THREE.Texture;
}

export class MaterialLibrary {
  private loader = new THREE.TextureLoader();
  private sets = new Map<string, PBRSet>();
  private lightmaps = new Map<string, THREE.Texture>();
  private upgradedCache = new Map<string, THREE.MeshStandardMaterial>();
  private afterlightMaterials: THREE.MeshStandardMaterial[] = [];
  private maxAnisotropy = 8;
  private afterlightEnabled = true;

  public async init(maxAnisotropy: number): Promise<void> {
    this.maxAnisotropy = Math.min(maxAnisotropy, 8);
    const aliases = [
      'cobblestone',
      'stone_wall',
      'roof_tiles',
      'plaster',
      'wood_planks',
      'bark',
      'mud',
      'metal',
    ];

    const lmAliases = ['medieval_house_a', 'medieval_house_b', 'taverna_codice', 'portao_privacidade'];

    await Promise.all([
      ...aliases.map(async (alias) => {
        const [map, normalMap, roughnessMap] = await Promise.all([
          this.loadTex(`/assets/textures/${alias}_diff.jpg`, true),
          this.loadTex(`/assets/textures/${alias}_nor.jpg`, false),
          this.loadTex(`/assets/textures/${alias}_rough.jpg`, false),
        ]);
        this.sets.set(alias, { map, normalMap, roughnessMap });
      }),
      ...lmAliases.map(async (lm) => {
        const tex = await this.loadTex(`/assets/textures/lightmaps/${lm}_lm.png`, false, false);
        tex.flipY = false; // glTF UV2 convention
        tex.channel = 1;
        this.lightmaps.set(lm, tex);
      }),
    ]);
  }

  private loadTex(url: string, isSRGB: boolean, repeat = true): Promise<THREE.Texture> {
    return new Promise((resolve) => {
      this.loader.load(
        url,
        (tex) => {
          if (repeat) {
            tex.wrapS = THREE.RepeatWrapping;
            tex.wrapT = THREE.RepeatWrapping;
          }
          tex.anisotropy = this.maxAnisotropy;
          if (isSRGB) tex.colorSpace = THREE.SRGBColorSpace;
          resolve(tex);
        },
        undefined,
        () => {
          const fallback = new THREE.DataTexture(new Uint8Array([220, 220, 220, 255]), 1, 1);
          fallback.needsUpdate = true;
          resolve(fallback);
        },
      );
    });
  }

  public getPBRMaterial(
    alias: string,
    repeatX = 1,
    repeatY = 1,
    opts?: {
      roughness?: number;
      metalness?: number;
      color?: number;
      normalScale?: number;
    },
  ): THREE.MeshStandardMaterial {
    const key = `${alias}_${repeatX}_${repeatY}_${opts?.color ?? 'def'}_${opts?.roughness ?? 'def'}`;
    const existing = this.upgradedCache.get(key);
    if (existing) return existing;

    const set = this.sets.get(alias);
    const mat = new THREE.MeshStandardMaterial({
      color: opts?.color ?? 0xffffff,
      roughness: opts?.roughness ?? 0.85,
      metalness: opts?.metalness ?? 0.05,
    });

    if (set) {
      const map = set.map.clone();
      const nor = set.normalMap.clone();
      const rough = set.roughnessMap.clone();
      for (const t of [map, nor, rough]) {
        t.wrapS = THREE.RepeatWrapping;
        t.wrapT = THREE.RepeatWrapping;
        t.repeat.set(repeatX, repeatY);
        t.anisotropy = this.maxAnisotropy;
        t.needsUpdate = true;
      }
      map.colorSpace = THREE.SRGBColorSpace;
      mat.map = map;
      mat.normalMap = nor;
      mat.normalScale = new THREE.Vector2(opts?.normalScale ?? 1.0, opts?.normalScale ?? 1.0);
      mat.roughnessMap = rough;
    }

    this.upgradedCache.set(key, mat);
    return mat;
  }

  /**
   * Generates a procedural organic feathered alpha mask for realistic wet cobblestone puddles.
   */
  public createPuddleAlphaMap(): THREE.CanvasTexture {
    const c = document.createElement('canvas');
    c.width = 256;
    c.height = 256;
    const ctx = c.getContext('2d')!;
    ctx.fillStyle = '#000';
    ctx.fillRect(0, 0, 256, 256);

    // Layered organic radial blobs to break any oval symmetry
    const blobs = [
      [128, 128, 92],
      [96, 118, 62],
      [164, 136, 58],
      [122, 92, 54],
      [142, 162, 48],
    ];
    for (const [x, y, r] of blobs) {
      const g = ctx.createRadialGradient(x, y, r * 0.25, x, y, r);
      g.addColorStop(0, 'rgba(255,255,255,0.95)');
      g.addColorStop(0.65, 'rgba(220,220,220,0.65)');
      g.addColorStop(1, 'rgba(0,0,0,0)');
      ctx.fillStyle = g;
      ctx.beginPath();
      ctx.arc(x, y, r, 0, Math.PI * 2);
      ctx.fill();
    }
    const tex = new THREE.CanvasTexture(c);
    return tex;
  }

  /**
   * Upgrades Blender exported placeholder materials on GLB meshes with real Poly Haven PBR maps
   * and optional Afterlight Cycles baked AO/Lightmap on UV2 (TEXCOORD_1).
   */
  public applyPBRToModel(root: THREE.Object3D, lightmapAlias?: string): void {
    const lmTex = lightmapAlias ? this.lightmaps.get(lightmapAlias) : undefined;

    root.traverse((obj) => {
      if (!(obj instanceof THREE.Mesh)) return;
      obj.castShadow = true;
      obj.receiveShadow = true;

      const upgradeOne = (m: THREE.Material): THREE.Material => {
        if (!(m instanceof THREE.MeshStandardMaterial)) return m;
        const name = m.name || '';
        let upgraded: THREE.MeshStandardMaterial | null = null;

        if (name.startsWith('MAT_StoneWall')) {
          upgraded = this.getPBRMaterial('stone_wall', 1.45, 1.45, {
            roughness: 0.94,
            color: 0xd0c6b8,
            normalScale: 1.35,
          });
        } else if (name.startsWith('MAT_Plaster')) {
          upgraded = this.getPBRMaterial('plaster', 1.25, 1.25, {
            roughness: 0.92,
            color: 0xdfd0b7,
            normalScale: 0.95,
          });
        } else if (name.startsWith('MAT_AgedWood')) {
          upgraded = this.getPBRMaterial('wood_planks', 1.5, 1.5, {
            roughness: 0.84,
            color: 0x61422c,
            normalScale: 1.15,
          });
        } else if (name.startsWith('MAT_RoofTiles')) {
          upgraded = this.getPBRMaterial('roof_tiles', 1.7, 1.7, {
            roughness: 0.86,
            color: 0xa6634b,
            normalScale: 1.25,
          });
        } else if (name.startsWith('MAT_DarkIron') || name.startsWith('MAT_ArmorSteel')) {
          upgraded = this.getPBRMaterial('metal', 2.0, 2.0, {
            roughness: name.startsWith('MAT_ArmorSteel') ? 0.34 : 0.46,
            metalness: 0.88,
            color: name.startsWith('MAT_ArmorSteel') ? 0x626b78 : 0x30343c,
            normalScale: 0.65,
          });
        } else if (name.startsWith('MAT_Bark')) {
          upgraded = this.getPBRMaterial('bark', 2.0, 3.0, {
            roughness: 0.94,
            color: 0x6e5844,
            normalScale: 1.3,
          });
        }

        if (!upgraded) return m;

        // Apply Afterlight baked Cycles lightmap/AO on UV2 if available for this static building
        if (lmTex && obj.geometry.attributes.uv1) {
          const clone = upgraded.clone();
          clone.aoMap = lmTex;
          clone.aoMapIntensity = this.afterlightEnabled ? 0.95 : 0.0;
          clone.lightMap = lmTex;
          clone.lightMapIntensity = this.afterlightEnabled ? 0.42 : 0.0;
          this.afterlightMaterials.push(clone);
          return clone;
        }
        return upgraded;
      };

      if (Array.isArray(obj.material)) {
        obj.material = obj.material.map(upgradeOne);
      } else if (obj.material) {
        obj.material = upgradeOne(obj.material);
      }
    });
  }

  public setAfterlightEnabled(enabled: boolean): void {
    this.afterlightEnabled = enabled;
    for (const mat of this.afterlightMaterials) {
      mat.aoMapIntensity = enabled ? 0.95 : 0.0;
      mat.lightMapIntensity = enabled ? 0.42 : 0.0;
      mat.needsUpdate = true;
    }
  }
}
