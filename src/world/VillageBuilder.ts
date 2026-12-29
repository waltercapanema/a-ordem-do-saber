import * as THREE from 'three';
import { Reflector } from 'three/examples/jsm/objects/Reflector.js';
import { Tree } from '@dgreenheck/ez-tree';
import { AssetLoader } from '@/characters/AssetLoader';
import { MaterialLibrary } from '@/rendering/MaterialLibrary';
import { PhysicsWorld } from '@/physics/PhysicsWorld';
import { AtmosphereSystem } from '@/rendering/AtmosphereSystem';

export interface InteractionPoint {
  id: string;
  label: string;
  position: THREE.Vector3;
  radius: number;
}

function buildInstancedFromGLB(
  glbRoot: THREE.Object3D,
  transforms: { pos: [number, number, number]; rotY?: number; scale?: number }[],
  castShadow = false,
): THREE.InstancedMesh | null {
  let sourceMesh: THREE.Mesh | null = null;
  glbRoot.traverse((o) => {
    if (!sourceMesh && o instanceof THREE.Mesh) sourceMesh = o;
  });
  if (!sourceMesh) return null;
  const mesh = sourceMesh as THREE.Mesh;
  const inst = new THREE.InstancedMesh(mesh.geometry, mesh.material, transforms.length);
  inst.castShadow = castShadow;
  inst.receiveShadow = true;
  const dummy = new THREE.Object3D();
  transforms.forEach((t, i) => {
    dummy.position.set(t.pos[0], t.pos[1], t.pos[2]);
    dummy.rotation.set(0, t.rotY ?? 0, 0);
    dummy.scale.setScalar(t.scale ?? 1);
    dummy.updateMatrix();
    inst.setMatrixAt(i, dummy.matrix);
  });
  inst.instanceMatrix.needsUpdate = true;
  return inst;
}

/**
 * v6.0 Vertical Slice ("Vila da Iniciação")
 * Combines the R&D Lab validated pipeline (WebGPURenderer + EZ-Tree + Poly Haven CC0 photogrammetry + DEM terrain)
 * with the hero medieval architecture, realistic 1:7.5 Mestre Aldric, and cape-free dark-armored protagonist.
 */
export class VillageBuilder {
  public group = new THREE.Group();
  public foliageGroup = new THREE.Group();
  public interactions: InteractionPoint[] = [];
  public lanternLights: { light: THREE.PointLight; baseIntensity: number; phase: number }[] = [];

  private heroReflector: Reflector | null = null;
  private webgpuPuddleSurface: THREE.Mesh | null = null;
  private wetPuddleMat: THREE.MeshStandardMaterial | null = null;
  private swayTrees: { obj: THREE.Object3D; baseRotZ: number; phase: number }[] = [];
  private ezTrees: Tree[] = [];
  private gateIsOpen = false;
  private gatePortalGlow: THREE.Mesh | null = null;
  private exteriorAldricMixer: THREE.AnimationMixer | null = null;
  private physics: PhysicsWorld;

  // Tavern on the RIGHT foreground (matching referencia_oficial_usuario.jpg)
  public readonly tavernDoorPos = new THREE.Vector3(4.8, 0, 4.2);
  public readonly gatePos = new THREE.Vector3(0, 0, -22.0);

  constructor(physics: PhysicsWorld) {
    this.physics = physics;
    this.group.name = 'VilaDaIniciacao_VerticalSlice_v60';
    this.foliageGroup.name = 'VilaFoliageGroup';
    this.group.add(this.foliageGroup);
  }

  public setPlanarReflectionEnabled(enabled: boolean): void {
    if (this.heroReflector) {
      this.heroReflector.visible = enabled;
    }
    if (this.webgpuPuddleSurface) {
      this.webgpuPuddleSurface.visible = enabled;
    }
  }

  public setFoliageEnabled(enabled: boolean): void {
    this.foliageGroup.visible = enabled;
  }

  private createOrganicPuddleShape(): THREE.ShapeGeometry {
    const pts = [
      new THREE.Vector2(-0.85, -4.4),
      new THREE.Vector2(0.45, -4.8),
      new THREE.Vector2(1.15, -2.6),
      new THREE.Vector2(0.85, -0.4),
      new THREE.Vector2(1.25, 2.0),
      new THREE.Vector2(0.75, 4.5),
      new THREE.Vector2(-0.45, 4.7),
      new THREE.Vector2(-1.05, 2.2),
      new THREE.Vector2(-0.72, -0.3),
      new THREE.Vector2(-1.12, -2.5),
    ];
    const curve = new THREE.SplineCurve(pts);
    const shape = new THREE.Shape(curve.getPoints(48));
    return new THREE.ShapeGeometry(shape, 1);
  }

  public async build(
    scene: THREE.Scene,
    assetLoader: AssetLoader,
    materials: MaterialLibrary,
    atmosphere: AtmosphereSystem,
    gateInitiallyOpen: boolean,
    isWebGPURenderer = false,
  ): Promise<void> {
    this.gateIsOpen = gateInitiallyOpen;

    // 1. Outer natural meadow/earth terrain + 3D-Displaced Cobblestone Street
    const outerGround = new THREE.Mesh(
      new THREE.PlaneGeometry(280, 280),
      materials.getPBRMaterial('mud', 38, 38, { roughness: 0.96, color: 0x5c664a, normalScale: 1.15 }),
    );
    outerGround.rotation.x = -Math.PI / 2;
    outerGround.position.y = -0.04;
    outerGround.receiveShadow = true;
    this.group.add(outerGround);

    // Load all real CC0 & sculpted hero GLBs in parallel
    const [
      cobbleStreet,
      alpineVista,
      castle,
      tavern,
      house1,
      house2,
      gatehouse,
      cart,
      heroTree,
      rockFacePh,
      tavernIvy,
      stoneWall,
      gateBanner,
      hayBale,
      tavernHangingSign,
      crateOpt,
      aldricExt,
      barrelOpt,
      lanternOpt,
      bucket,
      phRocks,
      phGrass,
      phFern,
      phFlowers,
      phShrub,
      phBush,
    ] = await Promise.all([
      assetLoader.load('/assets/hero_v4/cobble_street_3d.glb', false),
      assetLoader.load('/assets/v5/10_terreno_montanhoso_v5.glb', false),
      assetLoader.load('/assets/v5/08_castelo_cidadela_v5.glb', false),
      assetLoader.load('/assets/hero_v4/tavern_ready.glb', false),
      assetLoader.load('/assets/hero_v4/house1_ready.glb', false),
      assetLoader.load('/assets/hero_v4/house2_ready.glb', false),
      assetLoader.load('/assets/hero_v4/gatehouse_ready.glb', false),
      assetLoader.load('/assets/hero_v4/cart_ready.glb', false),
      assetLoader.load('/assets/hero_v4/hero_tree_ph.glb', false),
      assetLoader.load('/assets/v5_source/rock_face_01/rock_face_01_1k.gltf', false),
      assetLoader.load('/assets/hero_v4/tavern_ivy_v41.glb', false),
      assetLoader.load('/assets/hero_v4/stone_wall_section.glb', false),
      assetLoader.load('/assets/hero_v4/gatehouse_banner_v42.glb', false),
      assetLoader.load('/assets/hero_v4/hay_bale_v42.glb', false),
      assetLoader.load('/assets/hero_v4/tavern_hanging_sign_v42.glb', false),
      assetLoader.load('/assets/environments/optimized/crate_opt.glb', false),
      assetLoader.load('/assets/characters/mestre_aldric.glb', false),
      assetLoader.load('/assets/environments/optimized/barrel_opt.glb', false),
      assetLoader.load('/assets/environments/optimized/lantern_opt.glb', false),
      assetLoader.load('/assets/hero_v4/ph_bucket/wooden_bucket_01_1k.gltf', false),
      assetLoader.load('/assets/hero_v4/ph_rocks/rock_moss_set_01_1k.gltf', false),
      assetLoader.load('/assets/hero_v4/ph_grass/grass_medium_01_1k.gltf', false),
      assetLoader.load('/assets/hero_v4/ph_fern/fern_02_1k.gltf', false),
      assetLoader.load('/assets/hero_v4/ph_flowers/flower_heliophila_1k.gltf', false),
      assetLoader.load('/assets/v5_source/shrub_02/shrub_02_1k.gltf', false),
      assetLoader.load('/assets/v5_source/wild_rooibos_bush/wild_rooibos_bush_1k.gltf', false),
    ]);

    // Apply matte, worn, low-sheen 2K Poly Haven Cobblestone PBR (eliminating artificial specular shine)
    const cobbleMat = materials.getPBRMaterial('cobblestone', 0.68, 0.68, {
      roughness: 0.90,
      color: 0x8a8176,
      normalScale: 2.25,
    });
    cobbleMat.envMapIntensity = 0.24;
    cobbleStreet.scene.traverse((o) => {
      if (o instanceof THREE.Mesh) {
        o.material = cobbleMat;
        o.receiveShadow = true;
      }
    });
    cobbleStreet.scene.position.set(0, 0, -2);
    this.group.add(cobbleStreet.scene);

    // 2. Physically Coherent Rainwater Puddle (Dry Cobble -> Outer Damp Halo -> Inner Saturated Stone -> Water Surface)
    const puddleAlpha = materials.createPuddleAlphaMap();
    const dampOuterMat = new THREE.MeshStandardMaterial({
      color: 0x3b322b,
      roughness: 0.38,
      metalness: 0.05,
      alphaMap: puddleAlpha,
      transparent: true,
      opacity: 0.44,
      depthWrite: false,
    });
    const dampOuter = new THREE.Mesh(new THREE.PlaneGeometry(5.4, 14.4), dampOuterMat);
    dampOuter.rotation.x = -Math.PI / 2;
    dampOuter.position.set(2.05, 0.048, 6.2);
    this.group.add(dampOuter);

    const dampInnerMat = new THREE.MeshStandardMaterial({
      color: 0x26201b,
      roughness: 0.16,
      metalness: 0.09,
      alphaMap: puddleAlpha,
      transparent: true,
      opacity: 0.68,
      depthWrite: false,
    });
    const dampInner = new THREE.Mesh(new THREE.PlaneGeometry(4.2, 12.6), dampInnerMat);
    dampInner.rotation.x = -Math.PI / 2;
    dampInner.position.set(2.05, 0.053, 6.2);
    this.group.add(dampInner);

    const heroPuddleGeo = this.createOrganicPuddleShape();
    const rippleNor = this.createWaterRippleNormalMap();

    if (!isWebGPURenderer) {
      this.heroReflector = new Reflector(heroPuddleGeo, {
        clipBias: 0.003,
        textureWidth: 512,
        textureHeight: 512,
        color: 0x7e878e,
      });
      this.heroReflector.rotation.x = -Math.PI / 2;
      this.heroReflector.position.set(2.05, 0.058, 6.2);
      this.heroReflector.scale.set(0.92, 0.94, 1);
      this.group.add(this.heroReflector);
    } else {
      // WebGPU-native glossy HDRI Fresnel water surface (Reflector.js uses legacy GLSL ShaderMaterial)
      const webgpuWaterMat = new THREE.MeshStandardMaterial({
        color: 0x5c6e7e,
        roughness: 0.05,
        metalness: 0.32,
        envMapIntensity: 1.85,
        normalMap: rippleNor,
        normalScale: new THREE.Vector2(0.28, 0.28),
        transparent: true,
        opacity: 0.84,
      });
      this.webgpuPuddleSurface = new THREE.Mesh(heroPuddleGeo, webgpuWaterMat);
      this.webgpuPuddleSurface.rotation.x = -Math.PI / 2;
      this.webgpuPuddleSurface.position.set(2.05, 0.058, 6.2);
      this.webgpuPuddleSurface.scale.set(0.92, 0.94, 1);
      this.group.add(this.webgpuPuddleSurface);
    }

    this.wetPuddleMat = new THREE.MeshStandardMaterial({
      color: 0x7d8e9e,
      roughness: 0.12,
      metalness: 0.14,
      normalMap: rippleNor,
      normalScale: new THREE.Vector2(0.32, 0.32),
      alphaMap: puddleAlpha,
      transparent: true,
      opacity: isWebGPURenderer ? 0.18 : 0.34,
      depthWrite: false,
    });
    const puddleOverlay = new THREE.Mesh(new THREE.PlaneGeometry(3.4, 11.4), this.wetPuddleMat);
    puddleOverlay.rotation.x = -Math.PI / 2;
    puddleOverlay.position.set(2.05, 0.062, 6.2);
    this.group.add(puddleOverlay);

    // 3. v5.0 Hydraulic-Erosion DEM Alpine Mountains (planar 1024px snow/granite/forest map — ZERO UV stripes!)
    alpineVista.scene.traverse((o) => {
      if (o instanceof THREE.Mesh && o.material instanceof THREE.MeshStandardMaterial) {
        o.material.roughness = 0.92;
        o.material.metalness = 0.02;
        o.material.emissive = new THREE.Color(0x4a5e78);
        o.material.emissiveIntensity = 0.16;
        o.material.side = THREE.DoubleSide;
      }
    });
    this.group.add(alpineVista.scene);

    // v6.0 Multi-Tower Citadel Castle seated solidly into DEM mountain ridge (zero sky gap underneath!)
    castle.scene.position.set(11.0, 12.8, -58.0);
    castle.scene.rotation.y = -0.26;
    castle.scene.scale.set(0.84, 0.80, 0.84);
    this.group.add(castle.scene);

    // Hanging Wrought-Iron Ordem do Saber Tavern Bracket Sign with crisp Golden Scales emblem
    const hSign = tavernHangingSign.scene;
    const emblemTex = new THREE.TextureLoader().load('/assets/textures/ordem_crimson_cloak_emblem.png');
    emblemTex.colorSpace = THREE.SRGBColorSpace;
    const plaque = new THREE.Mesh(
      new THREE.BoxGeometry(0.78, 1.04, 0.06),
      new THREE.MeshStandardMaterial({ map: emblemTex, roughness: 0.72, metalness: 0.12 }),
    );
    plaque.position.set(0.82, -0.62, 0);
    hSign.add(plaque);
    hSign.position.set(5.1, 4.15, 1.35);
    hSign.rotation.y = Math.PI;
    this.group.add(hSign);

    // Naturalistic Botanical Climbing Ivy & Blossoms on Taverna do Saber + Left House
    const ivyPlacements: [number, number, number, number, number][] = [
      [4.95, 0.05, 1.4, -Math.PI * 0.5, 1.0],
      [4.95, 0.05, 7.6, -Math.PI * 0.5, 0.88],
      [-5.35, 0.1, 7.4, Math.PI * 0.5, 0.92],
    ];
    for (const [ix, iy, iz, iry, isc] of ivyPlacements) {
      const iv = tavernIvy.scene.clone(true);
      iv.position.set(ix, iy, iz);
      iv.rotation.y = iry;
      iv.scale.setScalar(isc);
      iv.traverse((o) => {
        if (o instanceof THREE.Mesh && o.material instanceof THREE.MeshStandardMaterial) {
          o.material.side = THREE.DoubleSide;
          o.material.alphaTest = 0.35;
        }
      });
      this.foliageGroup.add(iv);
    }

    // Instanced Perimeter Stone Walls (reducing draw calls)
    const wallInst = buildInstancedFromGLB(
      stoneWall.scene,
      [
        { pos: [14.5, 0, 10.5], rotY: 0.2 }, { pos: [19.5, 0, 13.5], rotY: 0.5 },
        { pos: [-14.5, 0, 10.5], rotY: -0.2 }, { pos: [-19.5, 0, 13.5], rotY: -0.5 },
        { pos: [14.2, 0, -14.5], rotY: -0.1 }, { pos: [-14.2, 0, -14.5], rotY: 0.1 },
        { pos: [9.5, 0, -22.2], rotY: 0 }, { pos: [-9.5, 0, -22.2], rotY: 0 },
      ],
      true,
    );
    if (wallInst) this.group.add(wallInst);

    // v6.0 Naturalistic @dgreenheck/ez-tree Conifers & Deciduous Trees (optimized leaf density for 60 FPS target)
    const ezTreeSpecs: { preset: string; pos: [number, number, number]; scale: number; rotY: number; seed: number }[] = [
      { preset: 'Pine Medium', pos: [-14.5, 0, -19.5], scale: 0.42, rotY: 0.2, seed: 101 },
      { preset: 'Pine Medium', pos: [14.5, 0, -19.5],  scale: 0.44, rotY: 1.4, seed: 102 },
      { preset: 'Pine Medium', pos: [-20.5, 0, -26.5], scale: 0.48, rotY: 2.1, seed: 103 },
      { preset: 'Pine Medium', pos: [20.5, 0, -26.5],  scale: 0.46, rotY: 0.8, seed: 104 },
      { preset: 'Pine Medium', pos: [-11.5, 0, -31.0], scale: 0.48, rotY: 3.0, seed: 105 },
      { preset: 'Oak Medium',  pos: [-16.8, 0, 4.5],   scale: 0.36, rotY: 2.4, seed: 201 },
      { preset: 'Oak Medium',  pos: [15.8, 0, 8.8],    scale: 0.37, rotY: 0.6, seed: 202 },
      { preset: 'Pine Medium', pos: [-9.0, 0, 24.5],   scale: 0.40, rotY: 1.8, seed: 107 },
      { preset: 'Pine Medium', pos: [9.0, 0, 24.5],    scale: 0.40, rotY: 0.5, seed: 108 },
    ];
    for (const spec of ezTreeSpecs) {
      const tree = new Tree();
      tree.loadPreset(spec.preset as Parameters<Tree['loadPreset']>[0]);
      tree.options.seed = spec.seed;
      if (tree.options.leaves && typeof tree.options.leaves.count === 'number') {
        tree.options.leaves.count = Math.max(8, Math.round(tree.options.leaves.count * 0.65));
      }
      tree.generate();
      tree.position.set(spec.pos[0], spec.pos[1], spec.pos[2]);
      tree.rotation.y = spec.rotY;
      tree.scale.setScalar(spec.scale);
      tree.traverse((o) => {
        if (o instanceof THREE.Mesh) {
          o.castShadow = true;
          o.receiveShadow = true;
        }
      });
      this.ezTrees.push(tree);
      this.foliageGroup.add(tree);
    }

    // Poly Haven CC0 Photogrammetry Boulders (rock_face_01) grounding street borders & mountain foothills
    const rockFaceInst = buildInstancedFromGLB(
      rockFacePh.scene,
      [
        { pos: [-12.8, -0.35, -14.5], rotY: 0.4, scale: 0.72 },
        { pos: [12.5, -0.35, -14.8],  rotY: 2.1, scale: 0.68 },
        { pos: [-15.2, -0.4, 9.8],    rotY: 1.1, scale: 0.62 },
        { pos: [14.2, -0.4, 10.2],    rotY: 2.8, scale: 0.58 },
        { pos: [-11.5, -0.3, 18.5],   rotY: 0.9, scale: 0.66 },
        { pos: [11.8, -0.3, 18.0],    rotY: 1.9, scale: 0.64 },
      ],
      true,
    );
    if (rockFaceInst) this.group.add(rockFaceInst);

    // Poly Haven CC0 Natural Grass Tufts along curbs & meadow borders (zero rectangular strips!)
    const phGrassTransforms: { pos: [number, number, number]; rotY: number; scale: number }[] = [];
    let gSeed = 1337;
    const gRand = () => {
      gSeed = (gSeed * 16807) % 2147483647;
      return (gSeed - 1) / 2147483646;
    };
    while (phGrassTransforms.length < 95) {
      const gx = (gRand() - 0.5) * 34;
      const gz = (gRand() - 0.5) * 44;
      if (Math.abs(gx) < 4.9 && gz > -21 && gz < 17) continue;
      if (gx > 5.3 && gx < 12.2 && gz > 0.2 && gz < 8.4) continue;
      if (gx < -5.8 && gx > -13.5 && gz > -12.0 && gz < 10.5) continue;
      phGrassTransforms.push({
        pos: [gx, -0.02, gz],
        rotY: gRand() * Math.PI * 2,
        scale: 1.15 + gRand() * 0.95,
      });
    }
    const phGrassExtra = buildInstancedFromGLB(phGrass.scene, phGrassTransforms, false);
    if (phGrassExtra) this.foliageGroup.add(phGrassExtra);

    // Instanced Poly Haven CC0 Shrubs & Wild Bushes filling bare brown dirt edges!
    const shrubCoords: [number, number, number, number][] = [
      [11.5, 9.5, 1.6, 0.3], [13.5, 6.2, 1.8, 1.4], [12.0, -5.5, 1.7, 2.2],
      [10.8, -11.5, 1.6, 0.9], [-11.5, 10.5, 1.7, 1.9], [-12.0, 4.0, 1.6, 0.5],
      [-10.5, -10.5, 1.8, 2.7], [-6.8, 19.0, 1.9, 1.1], [6.8, 19.0, 1.9, 2.5],
      [-1.5, 21.0, 2.0, 0.7], [3.5, 20.5, 1.8, 3.0],
    ];
    const shrubInst = buildInstancedFromGLB(
      phShrub.scene,
      shrubCoords.map(([x, z, s, ry]) => ({ pos: [x, 0, z] as [number, number, number], rotY: ry, scale: s })),
      false,
    );
    if (shrubInst) this.foliageGroup.add(shrubInst);

    const bushInst = buildInstancedFromGLB(
      phBush.scene,
      shrubCoords.map(([x, z, s, ry]) => ({ pos: [x + 1.4, 0, z - 1.1] as [number, number, number], rotY: ry + 1.2, scale: s * 0.95 })),
      false,
    );
    if (bushInst) this.foliageGroup.add(bushInst);

    // Scatter Poly Haven purple medieval flowers around Tavern base, curbs, and left house
    const flowerCoords: [number, number, number][] = [
      [5.1, 2.1, 1.5], [5.1, 6.2, 1.4], [5.3, 8.8, 1.6],
      [-5.5, 8.2, 1.5], [-5.5, 2.4, 1.4], [-5.8, -3.0, 1.5],
    ];
    for (const [fx, fz, fs] of flowerCoords) {
      const fl = phFlowers.scene.clone(true);
      fl.position.set(fx, 0.02, fz);
      fl.rotation.y = fx + fz;
      fl.scale.setScalar(fs);
      this.foliageGroup.add(fl);
    }

    // 4. HERO ARCHITECTURE — Right Foreground: TAVERNA DO SABER + Supporting Side House closing right horizon
    const tavernObj = tavern.scene;
    tavernObj.position.set(8.6, 0, 4.2);
    tavernObj.rotation.y = -Math.PI * 0.5;
    this.group.add(tavernObj);
    this.physics.addStaticBox({ x: 8.6, y: 4.5, z: 4.2, hx: 3.6, hy: 4.5, hz: 4.1 });
    this.addTavernSignboard();

    // Supporting right-flank medieval house closing off the empty ground visible in shot 04
    const hRightClose = house1.scene.clone(true);
    hRightClose.position.set(16.8, 0, 13.0);
    hRightClose.rotation.y = -Math.PI * 0.68;
    this.group.add(hRightClose);

    // v6.0 Realistic 1:7.5 Adult Human NPC Mestre Aldric (preserving distinct face, linen tunic & leather apron PBR)
    const aldricObj = aldricExt.scene;
    aldricObj.traverse((o) => {
      if (o instanceof THREE.Mesh) {
        o.castShadow = true;
        o.receiveShadow = true;
      }
    });
    aldricObj.position.set(4.5, 0.02, 4.6);
    aldricObj.rotation.y = -Math.PI * 0.55;
    this.group.add(aldricObj);

    // Grounded soft AO contact shadows under NPC, cart, barrels & bucket
    const cCanv = document.createElement('canvas');
    cCanv.width = 64;
    cCanv.height = 64;
    const cCtx = cCanv.getContext('2d')!;
    const cGrad = cCtx.createRadialGradient(32, 32, 4, 32, 32, 30);
    cGrad.addColorStop(0, 'rgba(10, 10, 14, 0.62)');
    cGrad.addColorStop(0.6, 'rgba(10, 10, 14, 0.24)');
    cGrad.addColorStop(1, 'rgba(10, 10, 14, 0)');
    cCtx.fillStyle = cGrad;
    cCtx.fillRect(0, 0, 64, 64);
    const contactMat = new THREE.MeshBasicMaterial({
      map: new THREE.CanvasTexture(cCanv),
      transparent: true,
      depthWrite: false,
    });
    const contactSpots: [number, number, number][] = [
      [4.5, 4.6, 1.25],   // Mestre Aldric
      [-5.3, 9.5, 2.6],   // Wooden Cart
      [4.8, 7.6, 1.1],    // Tavern Barrels
      [5.3, 8.5, 1.05],
      [4.5, 6.8, 0.75],   // Wooden Bucket
    ];
    for (const [cx, cz, cr] of contactSpots) {
      const sh = new THREE.Mesh(new THREE.PlaneGeometry(cr, cr), contactMat);
      sh.rotation.x = -Math.PI / 2;
      sh.position.set(cx, 0.045, cz);
      this.group.add(sh);
    }
    if (aldricExt.animations.length > 0) {
      this.exteriorAldricMixer = new THREE.AnimationMixer(aldricObj);
      const idleClip = aldricExt.animations.find((a) => a.name.toLowerCase().includes('idle')) ?? aldricExt.animations[0];
      this.exteriorAldricMixer.clipAction(idleClip).play();
      this.exteriorAldricMixer.update(0.1);
    }

    // 5. HERO ARCHITECTURE — Two Distinct Medieval Buildings on Left + Right Midground
    const h1 = house1.scene;
    h1.position.set(-9.2, 0, 4.5);
    h1.rotation.y = Math.PI * 0.5;
    this.group.add(h1);
    this.physics.addStaticBox({ x: -9.2, y: 4.2, z: 4.5, hx: 3.7, hy: 4.2, hz: 4.2 });

    const h2 = house2.scene;
    h2.position.set(-8.6, 0, -6.8);
    h2.rotation.y = Math.PI * 0.48;
    this.group.add(h2);
    this.physics.addStaticBox({ x: -8.6, y: 3.0, z: -6.8, hx: 2.9, hy: 3.0, hz: 3.2 });
    const forgeGlow = new THREE.PointLight(0xff6b22, 9.0, 12, 1.6);
    forgeGlow.position.set(-8.0, 1.6, -6.8);
    this.group.add(forgeGlow);

    const h3 = house1.scene.clone(true);
    h3.position.set(9.4, 0, -7.2);
    h3.rotation.y = -Math.PI * 0.52;
    this.group.add(h3);
    this.physics.addStaticBox({ x: 9.4, y: 4.2, z: -7.2, hx: 3.7, hy: 4.2, hz: 4.2 });

    // 6. Monumental Weathered Stone Castle Gatehouse + Twin Crimson Ordem do Saber Banners
    const gateObj = gatehouse.scene;
    gateObj.traverse((o) => {
      if (o instanceof THREE.Mesh && o.material instanceof THREE.MeshStandardMaterial) {
        o.material.color.setHex(0xc4b9aa); // Natural weathered limestone aging
        o.material.roughness = 0.88;
      }
    });
    gateObj.position.copy(this.gatePos);
    this.group.add(gateObj);
    this.physics.addStaticBox({ x: -5.4, y: 5.5, z: -22.0, hx: 2.4, hy: 5.5, hz: 4.5 });
    this.physics.addStaticBox({ x: 5.4, y: 5.5, z: -22.0, hx: 2.4, hy: 5.5, hz: 4.5 });

    // Twin Crimson Ordem do Saber Banners hanging on the front of the Gatehouse towers (matching reference!)
    for (const bx of [-3.85, 3.85]) {
      const b = gateBanner.scene.clone(true);
      b.position.set(bx, 8.6, -15.05);
      this.group.add(b);
    }

    // Subtle turquoise arcane light behind the portcullis when locked
    this.gatePortalGlow = new THREE.Mesh(
      new THREE.SphereGeometry(0.01, 4, 4),
      new THREE.MeshBasicMaterial({ color: 0x06b2b2, visible: false }),
    );
    const sealLight = new THREE.PointLight(0x06b2b2, 3.2, 9, 1.6);
    this.gatePortalGlow.add(sealLight);
    this.gatePortalGlow.position.set(0, 2.8, -21.2);
    this.gatePortalGlow.visible = !this.gateIsOpen;
    this.group.add(this.gatePortalGlow);

    if (!this.gateIsOpen) {
      this.physics.addStaticBox({ id: 'gate_blocker', x: 0, y: 2.5, z: -21.0, hx: 2.8, hy: 2.5, hz: 0.8 });
    }
    this.physics.addStaticBox({ x: -18, y: 4, z: 0, hx: 1, hy: 4, hz: 36 });
    this.physics.addStaticBox({ x: 18, y: 4, z: 0, hx: 1, hy: 4, hz: 36 });
    this.physics.addStaticBox({ x: 0, y: 4, z: 26, hx: 18, hy: 4, hz: 1 });
    this.physics.addStaticBox({ x: 0, y: 4, z: -36, hx: 18, hy: 4, hz: 1 });

    // 7. Rich Medieval Street Props (Cart, Hay Bales, Instanced Barrels & Crates, Bucket, Warm Lanterns)
    cart.scene.position.set(-5.3, 0, 9.5);
    cart.scene.rotation.y = 0.42;
    this.group.add(cart.scene);

    const hayInst = buildInstancedFromGLB(
      hayBale.scene,
      [
        { pos: [-6.4, 0, 11.4], rotY: 0.3, scale: 1.05 },
        { pos: [-5.1, 0, 12.1], rotY: 1.4, scale: 0.82 },
      ],
      true,
    );
    if (hayInst) this.group.add(hayInst);

    const crateInst = buildInstancedFromGLB(
      crateOpt.scene,
      [
        { pos: [-5.5, 0, -2.2], rotY: 0.25, scale: 0.85 },
        { pos: [5.4, 0, -1.8], rotY: -0.4, scale: 0.82 },
      ],
      true,
    );
    if (crateInst) this.group.add(crateInst);

    const barrelInst = buildInstancedFromGLB(
      barrelOpt.scene,
      [
        { pos: [4.8, 0, 7.6], scale: 1.05 },
        { pos: [5.3, 0, 8.5], rotY: 1.2, scale: 1.0 },
        { pos: [4.9, 0, 0.8], rotY: 0.5, scale: 1.05 },
        { pos: [-5.6, 0, 1.2], rotY: 1.8, scale: 1.05 },
        { pos: [-5.4, 0, -4.5], rotY: 0.9, scale: 1.0 },
      ],
      true,
    );
    if (barrelInst) this.group.add(barrelInst);

    bucket.scene.position.set(4.5, 0, 6.8);
    bucket.scene.scale.setScalar(1.2);
    this.group.add(bucket.scene);

    // Warm Hanging Lanterns on Tavern Facade & Gatehouse Approach
    const lanternSpots: [number, number, number][] = [
      [5.0, 2.85, 5.8],  // Tavern entrance right lantern
      [5.0, 2.85, 2.6],  // Tavern entrance left lantern
      [-5.6, 2.9, 5.8],  // Left house lantern
      [-3.4, 3.2, -16.8], // Gatehouse left lantern
      [3.4, 3.2, -16.8],  // Gatehouse right lantern
    ];
    const lanternInst = buildInstancedFromGLB(
      lanternOpt.scene,
      lanternSpots.map(([x, y, z]) => ({ pos: [x, y - 0.18, z], scale: 1.2 })),
      false,
    );
    if (lanternInst) this.group.add(lanternInst);

    lanternSpots.forEach(([x, y, z], idx) => {
      const p = new THREE.Vector3(x, y, z);
      const l = new THREE.PointLight(0xff9b3d, 9.5, 16, 1.55);
      l.position.copy(p);
      this.group.add(l);
      this.lanternLights.push({ light: l, baseIntensity: 9.5, phase: idx * 1.4 });
      atmosphere.addLanternHalo(p, false, 1.45);
    });

    // 8. Photorealistic Poly Haven Vegetation (Gnarled Hero Trees, Mossy Rocks, Grass & Ferns)
    const treePlacements: [number, number, number, number][] = [
      [-6.5, 11.2, 1.55, 0.5],   // Overarching foreground left oak (matches reference!)
      [11.8, 11.8, 1.35, 2.2],   // Framing right foreground
      [-11.5, -14.5, 1.65, 1.1], // Left behind forge
      [11.5, -14.5, 1.65, 3.8],  // Right behind tavern/house
      [-13.5, -24.0, 1.8, 0.3],  // Left gatehouse flank
      [13.5, -24.0, 1.8, 2.9],   // Right gatehouse flank
      [-7.5, -31.0, 1.75, 0.7],  // Forest behind gate left
      [7.5, -32.0, 1.75, 2.5],   // Forest behind gate right
    ];
    treePlacements.forEach(([x, z, sc, ry], idx) => {
      const t = heroTree.scene.clone(true);
      t.position.set(x, 0, z);
      t.rotation.y = ry;
      t.scale.setScalar(sc);
      this.foliageGroup.add(t);
      this.swayTrees.push({ obj: t, baseRotZ: 0, phase: idx * 0.8 });
    });

    // Instanced Photorealistic Poly Haven Mossy Rocks, Grass & Ferns lining curbs
    const rockInst = buildInstancedFromGLB(
      phRocks.scene,
      [
        { pos: [-6.6, 0, 11.2], scale: 0.85 },
        { pos: [6.4, 0, 10.6], scale: 0.75 },
        { pos: [-7.4, 0, -15.0], scale: 1.1 },
        { pos: [7.4, 0, -15.2], scale: 1.05 },
      ],
      true,
    );
    if (rockInst) this.group.add(rockInst);

    const grassInst = buildInstancedFromGLB(
      phGrass.scene,
      [
        { pos: [-5.8, 0, 11.0], rotY: 1.2, scale: 1.4 }, { pos: [-5.6, 0, 8.0], rotY: 2.5, scale: 1.3 },
        { pos: [-5.9, 0, 2.2], rotY: 0.8, scale: 1.3 },  { pos: [-5.6, 0, -2.5], rotY: 3.1, scale: 1.4 },
        { pos: [-5.8, 0, -11.5], rotY: 1.9, scale: 1.5 }, { pos: [5.4, 0, 10.2], rotY: 0.4, scale: 1.4 },
        { pos: [5.2, 0, 1.4], rotY: 2.2, scale: 1.2 },   { pos: [5.6, 0, -2.8], rotY: 1.1, scale: 1.3 },
        { pos: [5.8, 0, -11.8], rotY: 2.8, scale: 1.4 },
      ],
      false,
    );
    if (grassInst) this.foliageGroup.add(grassInst);

    const fernInst = buildInstancedFromGLB(
      phFern.scene,
      [
        { pos: [-6.2, 0, 10.0], rotY: 0.5, scale: 1.2 }, { pos: [-6.1, 0, -1.5], rotY: 1.7, scale: 1.3 },
        { pos: [5.6, 0, 9.2], rotY: 2.4, scale: 1.2 },   { pos: [6.0, 0, -13.0], rotY: 0.9, scale: 1.3 },
      ],
      false,
    );
    if (fernInst) this.foliageGroup.add(fernInst);

    // Instanced carved stone road curbs lining both sides
    this.buildStoneCurbs(materials);

    // Register Interaction Points
    this.interactions = [
      {
        id: 'enter_tavern',
        label: 'Conversar / Entrar na Taverna do Saber',
        position: this.tavernDoorPos.clone(),
        radius: 4.8,
      },
      {
        id: 'gate_privacy',
        label: this.gateIsOpen
          ? 'Passagem Aberta — Floresta da Privacidade'
          : 'Portão da Floresta da Privacidade',
        position: new THREE.Vector3(0, 0, -17.5),
        radius: 4.8,
      },
    ];

    scene.add(this.group);
  }

  private addTavernSignboard(): void {
    const c = document.createElement('canvas');
    c.width = 512;
    c.height = 192;
    const ctx = c.getContext('2d')!;
    // Weathered dark oak wooden planks background (zero modern LED look!)
    ctx.fillStyle = '#24170e';
    ctx.fillRect(0, 0, 512, 192);
    for (let y = 0; y < 192; y += 4) {
      ctx.fillStyle = y % 8 === 0 ? 'rgba(18,10,5,0.45)' : 'rgba(62,40,22,0.22)';
      ctx.fillRect(0, y, 512, 2);
    }
    ctx.fillStyle = '#140c07';
    ctx.fillRect(0, 62, 512, 4);
    ctx.fillRect(0, 128, 512, 4);
    // Wrought-iron dark border & corner rivets
    ctx.strokeStyle = '#3b2b1d';
    ctx.lineWidth = 10;
    ctx.strokeRect(6, 6, 500, 180);
    ctx.strokeStyle = '#8b6f3d';
    ctx.lineWidth = 2;
    ctx.strokeRect(16, 16, 480, 160);
    for (const [rx, ry] of [[24, 24], [488, 24], [24, 168], [488, 168]]) {
      ctx.fillStyle = '#47433e';
      ctx.beginPath();
      ctx.arc(rx, ry, 5, 0, Math.PI * 2);
      ctx.fill();
    }

    ctx.fillStyle = '#d4b472';
    ctx.font = 'bold 40px Georgia, serif';
    ctx.textAlign = 'center';
    ctx.fillText('TAVERNA DO SABER', 256, 86);

    ctx.fillStyle = '#9ca89e';
    ctx.font = '600 20px Georgia, serif';
    ctx.fillText('ORDEM DO SABER • DIREITO DIGITAL', 256, 138);

    const tex = new THREE.CanvasTexture(c);
    tex.colorSpace = THREE.SRGBColorSpace;
    const board = new THREE.Mesh(
      new THREE.BoxGeometry(0.14, 0.92, 2.85),
      new THREE.MeshStandardMaterial({ map: tex, roughness: 0.92, metalness: 0.04 }),
    );
    board.position.set(5.15, 3.65, 4.2);
    board.castShadow = true;
    this.group.add(board);
  }

  private buildStoneCurbs(materials: MaterialLibrary): void {
    const curbGeo = new THREE.BoxGeometry(0.55, 0.24, 1.25);
    const curbMat = materials.getPBRMaterial('stone_wall', 1, 1, {
      roughness: 0.9,
      color: 0x9b9286,
      normalScale: 1.2,
    });
    const pts: [number, number][] = [];
    for (let z = -18; z <= 18; z += 1.32) {
      pts.push([-5.2, z]);
      pts.push([4.4, z]);
    }
    const inst = new THREE.InstancedMesh(curbGeo, curbMat, pts.length);
    inst.receiveShadow = true;
    const dummy = new THREE.Object3D();
    pts.forEach(([x, z], i) => {
      dummy.position.set(x, 0.08, z);
      dummy.rotation.set(0, ((i * 17) % 7 - 3) * 0.025, 0);
      dummy.scale.set(1, 0.88 + ((i * 13) % 5) * 0.07, 1);
      dummy.updateMatrix();
      inst.setMatrixAt(i, dummy.matrix);
    });
    inst.instanceMatrix.needsUpdate = true;
    this.group.add(inst);
  }

  private createWaterRippleNormalMap(): THREE.CanvasTexture {
    const c = document.createElement('canvas');
    c.width = 128;
    c.height = 128;
    const ctx = c.getContext('2d')!;
    const img = ctx.createImageData(128, 128);
    for (let y = 0; y < 128; y++) {
      for (let x = 0; x < 128; x++) {
        const nx = Math.sin((x / 128) * Math.PI * 6) * 0.25 + Math.cos((y / 128) * Math.PI * 4) * 0.15;
        const ny = Math.cos((y / 128) * Math.PI * 6) * 0.25 + Math.sin((x / 128) * Math.PI * 4) * 0.15;
        const idx = (y * 128 + x) * 4;
        img.data[idx] = Math.round((nx * 0.5 + 0.5) * 255);
        img.data[idx + 1] = Math.round((ny * 0.5 + 0.5) * 255);
        img.data[idx + 2] = 255;
        img.data[idx + 3] = 255;
      }
    }
    ctx.putImageData(img, 0, 0);
    const tex = new THREE.CanvasTexture(c);
    tex.wrapS = THREE.RepeatWrapping;
    tex.wrapT = THREE.RepeatWrapping;
    tex.repeat.set(2, 5);
    return tex;
  }

  public openGate(): void {
    if (this.gateIsOpen) return;
    this.gateIsOpen = true;
    this.physics.removeColliderById('gate_blocker');
    if (this.gatePortalGlow) this.gatePortalGlow.visible = false;
    const gateInt = this.interactions.find((i) => i.id === 'gate_privacy');
    if (gateInt) gateInt.label = 'Avançar para a Floresta da Privacidade';
  }

  public update(dt: number, elapsed: number): void {
    if (this.exteriorAldricMixer) this.exteriorAldricMixer.update(dt);
    for (const l of this.lanternLights) {
      l.light.intensity = l.baseIntensity + Math.sin(elapsed * 7.5 + l.phase) * 0.85;
    }
    if (this.wetPuddleMat?.normalMap) {
      this.wetPuddleMat.normalMap.offset.set(elapsed * 0.014, elapsed * 0.01);
    }
    for (const t of this.swayTrees) {
      t.obj.rotation.z = t.baseRotZ + Math.sin(elapsed * 1.05 + t.phase) * 0.012;
    }
    for (const t of this.ezTrees) {
      t.update(elapsed);
    }
    if (this.gatePortalGlow && this.gatePortalGlow.visible) {
      this.gatePortalGlow.rotation.z = elapsed * 0.5;
    }
  }
}
