import * as THREE from 'three';

export interface PBRSet {
  map: THREE.Texture;
  normalMap: THREE.Texture;
  roughnessMap: THREE.Texture;
}

export class MaterialLibrary {
  private loader = new THREE.TextureLoader();
  private sets = new Map<string, PBRSet>();
  private upgradedCache = new Map<string, THREE.MeshStandardMaterial>();
  private maxAnisotropy = 8;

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

    await Promise.all(
      aliases.map(async (alias) => {
        const [map, normalMap, roughnessMap] = await Promise.all([
          this.loadTex(`/assets/textures/${alias}_diff.jpg`, true),
          this.loadTex(`/assets/textures/${alias}_nor.jpg`, false),
          this.loadTex(`/assets/textures/${alias}_rough.jpg`, false),
        ]);
        this.sets.set(alias, { map, normalMap, roughnessMap });
      }),
    );
  }

  private loadTex(url: string, isSRGB: boolean): Promise<THREE.Texture> {
    return new Promise((resolve) => {
      this.loader.load(
        url,
        (tex) => {
          tex.wrapS = THREE.RepeatWrapping;
          tex.wrapT = THREE.RepeatWrapping;
          tex.anisotropy = this.maxAnisotropy;
          if (isSRGB) tex.colorSpace = THREE.SRGBColorSpace;
          resolve(tex);
        },
        undefined,
        () => {
          // Graceful fallback texture if any single map fails
          const fallback = new THREE.DataTexture(new Uint8Array([160, 150, 140, 255]), 1, 1);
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
   * Upgrades Blender exported placeholder materials on GLB meshes with real Poly Haven PBR maps.
   */
  public applyPBRToModel(root: THREE.Object3D): void {
    root.traverse((obj) => {
      if (!(obj instanceof THREE.Mesh)) return;
      obj.castShadow = true;
      obj.receiveShadow = true;

      const upgradeOne = (m: THREE.Material): THREE.Material => {
        if (!(m instanceof THREE.MeshStandardMaterial)) return m;
        const name = m.name || '';
        if (name.startsWith('MAT_StoneWall')) {
          return this.getPBRMaterial('stone_wall', 1.4, 1.4, { roughness: 0.92, normalScale: 1.25 });
        }
        if (name.startsWith('MAT_Plaster')) {
          return this.getPBRMaterial('plaster', 1.2, 1.2, { roughness: 0.9, color: 0xe6d7be, normalScale: 0.8 });
        }
        if (name.startsWith('MAT_AgedWood')) {
          return this.getPBRMaterial('wood_planks', 1.5, 1.5, { roughness: 0.82, color: 0x7b563a, normalScale: 1.0 });
        }
        if (name.startsWith('MAT_RoofTiles')) {
          return this.getPBRMaterial('roof_tiles', 1.6, 1.6, { roughness: 0.84, color: 0xb67258, normalScale: 1.1 });
        }
        if (name.startsWith('MAT_DarkIron') || name.startsWith('MAT_ArmorSteel')) {
          return this.getPBRMaterial('metal', 2.0, 2.0, {
            roughness: 0.42,
            metalness: 0.85,
            color: name.startsWith('MAT_ArmorSteel') ? 0x6f7782 : 0x3b3f47,
            normalScale: 0.6,
          });
        }
        return m;
      };

      if (Array.isArray(obj.material)) {
        obj.material = obj.material.map(upgradeOne);
      } else if (obj.material) {
        obj.material = upgradeOne(obj.material);
      }
    });
  }
}
