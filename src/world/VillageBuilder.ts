import * as THREE from 'three';
import { Reflector } from 'three/examples/jsm/objects/Reflector.js';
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
 * v4.0 Artistic Hero Street Slice ("Vila da Iniciação")
 * Modeled directly on referencias/referencia_oficial_usuario.jpg:
 * - Sculpted Medieval Timber Tavern ("Taverna do Saber") on right foreground with Mestre Aldric welcoming at entrance
 * - Two distinct sculpted medieval buildings on left (Half-Timbered House + Medieval Blacksmith Forge)
 * - Fortified Round-Tower Castle Gatehouse ahead
 * - 3D-displaced wet cobblestone street + elongated reflective puddle along right curb
 * - Poly Haven photorealistic gnarled tree, mossy rocks, grass, ferns, barrels, wooden bucket, and medieval cart
 * - Detailed displaced alpine mountain ridge & hilltop castle vista in warm golden-hour sunset
 */
export class VillageBuilder {
  public group = new THREE.Group();
  public interactions: InteractionPoint[] = [];
  public lanternLights: { light: THREE.PointLight; baseIntensity: number; phase: number }[] = [];

  private heroReflector: Reflector | null = null;
  private wetPuddleMat: THREE.MeshStandardMaterial | null = null;
  private swayTrees: { obj: THREE.Object3D; baseRotZ: number; phase: number }[] = [];
  private gateIsOpen = false;
  private gatePortalGlow: THREE.Mesh | null = null;
  private exteriorAldricMixer: THREE.AnimationMixer | null = null;
  private physics: PhysicsWorld;

  // Tavern on the RIGHT foreground (matching referencia_oficial_usuario.jpg)
  public readonly tavernDoorPos = new THREE.Vector3(4.8, 0, 4.2);
  public readonly gatePos = new THREE.Vector3(0, 0, -22.0);

  constructor(physics: PhysicsWorld) {
    this.physics = physics;
    this.group.name = 'VilaDaIniciacao_HeroSlice';
  }

  public setPlanarReflectionEnabled(enabled: boolean): void {
    if (this.heroReflector) {
      this.heroReflector.visible = enabled;
    }
  }

  public async build(
    scene: THREE.Scene,
    assetLoader: AssetLoader,
    materials: MaterialLibrary,
    atmosphere: AtmosphereSystem,
    gateInitiallyOpen: boolean,
  ): Promise<void> {
    this.gateIsOpen = gateInitiallyOpen;

    // 1. Outer natural meadow/earth terrain + 3D-Displaced Cobblestone Street
    const outerGround = new THREE.Mesh(
      new THREE.PlaneGeometry(280, 280),
      materials.getPBRMaterial('mud', 38, 38, { roughness: 0.95, color: 0x5c6448, normalScale: 1.15 }),
    );
    outerGround.rotation.x = -Math.PI / 2;
    outerGround.position.y = -0.04;
    outerGround.receiveShadow = true;
    this.group.add(outerGround);

    // Load all real CC0 & sculpted v4.1 hero GLBs in parallel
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
      heroPine,
      tavernIvy,
      stoneWall,
      aldricExt,
      barrelOpt,
      lanternOpt,
      bucket,
      phRocks,
      phGrass,
      phFern,
      phFlowers,
    ] = await Promise.all([
      assetLoader.load('/assets/hero_v4/cobble_street_3d.glb', false),
      assetLoader.load('/assets/hero_v4/alpine_vista.glb', false),
      assetLoader.load('/assets/hero_v4/citadel_castle_v41.glb', false),
      assetLoader.load('/assets/hero_v4/tavern_ready.glb', false),
      assetLoader.load('/assets/hero_v4/house1_ready.glb', false),
      assetLoader.load('/assets/hero_v4/house2_ready.glb', false),
      assetLoader.load('/assets/hero_v4/gatehouse_ready.glb', false),
      assetLoader.load('/assets/hero_v4/cart_ready.glb', false),
      assetLoader.load('/assets/hero_v4/hero_tree_ph.glb', false),
      assetLoader.load('/assets/hero_v4/hero_pine_ph.glb', false),
      assetLoader.load('/assets/hero_v4/tavern_ivy_v41.glb', false),
      assetLoader.load('/assets/hero_v4/stone_wall_section.glb', false),
      assetLoader.load('/assets/characters/mestre_aldric.glb', false),
      assetLoader.load('/assets/environments/optimized/barrel_opt.glb', false),
      assetLoader.load('/assets/environments/optimized/lantern_opt.glb', false),
      assetLoader.load('/assets/hero_v4/ph_bucket/wooden_bucket_01_1k.gltf', false),
      assetLoader.load('/assets/hero_v4/ph_rocks/rock_moss_set_01_1k.gltf', false),
      assetLoader.load('/assets/hero_v4/ph_grass/grass_medium_01_1k.gltf', false),
      assetLoader.load('/assets/hero_v4/ph_fern/fern_02_1k.gltf', false),
      assetLoader.load('/assets/hero_v4/ph_flowers/flower_heliophila_1k.gltf', false),
    ]);

    // Apply matte, worn, dirt-varied 2K Poly Haven Cobblestone PBR (eliminating excessive specular sheen)
    const cobbleMat = materials.getPBRMaterial('cobblestone', 0.72, 0.72, {
      roughness: 0.84,
      color: 0x797168,
      normalScale: 2.35,
    });
    cobbleMat.envMapIntensity = 0.42;
    cobbleStreet.scene.traverse((o) => {
      if (o instanceof THREE.Mesh) {
        o.material = cobbleMat;
        o.receiveShadow = true;
      }
    });
    cobbleStreet.scene.position.set(0, 0, -2);
    this.group.add(cobbleStreet.scene);

    // 2. Organic Damp Rainwater Puddle (roughness & ripple modulated — NO harsh flat mirror!)
    const puddleAlpha = materials.createPuddleAlphaMap();
    // Subtle dark wet-cobble transition ring around the puddle
    const dampRingMat = new THREE.MeshStandardMaterial({
      color: 0x26211c,
      roughness: 0.36,
      metalness: 0.08,
      alphaMap: puddleAlpha,
      transparent: true,
      opacity: 0.52,
      depthWrite: false,
    });
    const dampRing = new THREE.Mesh(new THREE.PlaneGeometry(4.4, 13.0), dampRingMat);
    dampRing.rotation.x = -Math.PI / 2;
    dampRing.position.set(2.05, 0.052, 6.2);
    this.group.add(dampRing);

    const heroPuddleGeo = new THREE.CircleGeometry(1.0, 32);
    heroPuddleGeo.scale(1.15, 4.6, 1.0);
    this.heroReflector = new Reflector(heroPuddleGeo, {
      clipBias: 0.003,
      textureWidth: 512,
      textureHeight: 512,
      color: 0x3b3630, // Attenuated dark rainwater reflection (not a crisp 100% mirror)
    });
    this.heroReflector.rotation.x = -Math.PI / 2;
    this.heroReflector.position.set(2.05, 0.058, 6.2);
    this.group.add(this.heroReflector);

    const rippleNor = this.createWaterRippleNormalMap();
    this.wetPuddleMat = new THREE.MeshStandardMaterial({
      color: 0x2c2822,
      roughness: 0.22,
      metalness: 0.25,
      normalMap: rippleNor,
      normalScale: new THREE.Vector2(0.45, 0.45),
      alphaMap: puddleAlpha,
      transparent: true,
      opacity: 0.68,
      depthWrite: false,
    });
    const puddleOverlay = new THREE.Mesh(new THREE.PlaneGeometry(3.4, 11.4), this.wetPuddleMat);
    puddleOverlay.rotation.x = -Math.PI / 2;
    puddleOverlay.position.set(2.05, 0.063, 6.2);
    this.group.add(puddleOverlay);

    // 3. 360° Ridged Snowy Alpine Mountains + Detailed Multi-Tower Medieval Citadel Castle
    const alpineStoneMat = materials.getPBRMaterial('stone_wall', 18, 18, {
      roughness: 0.94,
      color: 0xffffff,
      normalScale: 2.0,
    });
    alpineStoneMat.vertexColors = true;
    alpineStoneMat.side = THREE.DoubleSide;
    alpineVista.scene.traverse((o) => {
      if (o instanceof THREE.Mesh) {
        o.material = alpineStoneMat;
      }
    });
    this.group.add(alpineVista.scene);

    castle.scene.position.set(11.0, 20.5, -70.0);
    castle.scene.rotation.y = -0.25;
    castle.scene.scale.setScalar(1.05);
    this.group.add(castle.scene);

    // Climbing Ivy & Violet Blossoms on Taverna do Saber corner + left house facade
    const ivyTavern = tavernIvy.scene;
    ivyTavern.position.set(4.95, 0.05, 1.5);
    ivyTavern.rotation.y = -Math.PI * 0.5;
    this.group.add(ivyTavern);
    const ivyTavernRight = tavernIvy.scene.clone(true);
    ivyTavernRight.position.set(4.95, 0.05, 7.6);
    ivyTavernRight.rotation.y = -Math.PI * 0.5;
    ivyTavernRight.scale.set(0.85, 0.9, 0.85);
    this.group.add(ivyTavernRight);
    const ivyLeftHouse = tavernIvy.scene.clone(true);
    ivyLeftHouse.position.set(-5.35, 0.1, 7.4);
    ivyLeftHouse.rotation.y = Math.PI * 0.5;
    ivyLeftHouse.scale.set(0.9, 0.88, 0.9);
    this.group.add(ivyLeftHouse);

    // Dense Poly Haven Pines strictly flanking the village & foothills (NEVER blocking central street or Gatehouse!)
    const pinePlacements: [number, number, number, number][] = [
      [-16.5, -19.0, 1.05, 0.2], [16.5, -19.0, 1.05, 1.4],
      [-21.0, -29.0, 1.2, 2.1],  [21.0, -29.0, 1.2, 0.8],
      [-15.5, -36.0, 1.3, 3.0],  [15.5, -36.0, 1.3, 1.1],
      [-19.5, 4.0, 1.15, 2.4],   [19.5, 3.0, 1.15, 1.8],
      [-18.0, 17.0, 1.15, 0.9],  [18.0, 17.0, 1.15, 2.7],
      [-12.0, 26.0, 1.2, 1.5],   [12.0, 26.0, 1.2, 3.2],
    ];
    for (const [px, pz, ps, pry] of pinePlacements) {
      const p = heroPine.scene.clone(true);
      p.position.set(px, 0, pz);
      p.rotation.y = pry;
      p.scale.setScalar(ps);
      this.group.add(p);
    }

    const wallPlacements: [number, number, number][] = [
      [14.5, 10.5, 0.2], [19.5, 13.5, 0.5], [-14.5, 10.5, -0.2], [-19.5, 13.5, -0.5],
      [14.2, -14.5, -0.1], [-14.2, -14.5, 0.1], [9.5, -22.2, 0], [-9.5, -22.2, 0],
    ];
    for (const [wx, wz, wry] of wallPlacements) {
      const w = stoneWall.scene.clone(true);
      w.position.set(wx, 0, wz);
      w.rotation.y = wry;
      this.group.add(w);
    }

    // Scatter Poly Haven purple medieval flowers around Tavern base, curbs, and left house
    const flowerCoords: [number, number, number][] = [
      [5.1, 2.1, 1.6], [5.1, 6.2, 1.5], [5.3, 8.8, 1.7],
      [-5.5, 8.2, 1.6], [-5.5, 2.4, 1.5], [-5.8, -3.0, 1.6],
    ];
    for (const [fx, fz, fs] of flowerCoords) {
      const fl = phFlowers.scene.clone(true);
      fl.position.set(fx, 0.02, fz);
      fl.rotation.y = fx + fz;
      fl.scale.setScalar(fs);
      this.group.add(fl);
    }

    // 4. HERO ARCHITECTURE — Right Foreground: TAVERNA DO SABER
    const tavernObj = tavern.scene;
    tavernObj.position.set(8.6, 0, 4.2);
    tavernObj.rotation.y = -Math.PI * 0.5; // Front arched doorway faces West (-X) onto the street
    this.group.add(tavernObj);
    this.physics.addStaticBox({ x: 8.6, y: 4.5, z: 4.2, hx: 3.6, hy: 4.5, hz: 4.1 });
    this.addTavernSignboard();

    // Welcoming NPC Mestre Aldric standing right outside the Tavern doorway (matching reference!)
    const aldricObj = aldricExt.scene;
    aldricObj.position.set(4.5, 0.02, 4.6);
    aldricObj.rotation.y = -Math.PI * 0.55;
    this.group.add(aldricObj);
    if (aldricExt.animations.length > 0) {
      this.exteriorAldricMixer = new THREE.AnimationMixer(aldricObj);
      const idleClip = aldricExt.animations.find((a) => a.name.toLowerCase().includes('idle')) ?? aldricExt.animations[0];
      this.exteriorAldricMixer.clipAction(idleClip).play();
      this.exteriorAldricMixer.update(0.1);
    }

    // 5. HERO ARCHITECTURE — Two Distinct Medieval Buildings on Left + Right Midground
    // Building 1 (Left Foreground): Half-Timbered Medieval House
    const h1 = house1.scene;
    h1.position.set(-9.2, 0, 4.5);
    h1.rotation.y = Math.PI * 0.5;
    this.group.add(h1);
    this.physics.addStaticBox({ x: -9.2, y: 4.2, z: 4.5, hx: 3.7, hy: 4.2, hz: 4.2 });

    // Building 2 (Left Midground): Open-Timber Medieval Blacksmith Forge with glowing hearth
    const h2 = house2.scene;
    h2.position.set(-8.6, 0, -6.8);
    h2.rotation.y = Math.PI * 0.48;
    this.group.add(h2);
    this.physics.addStaticBox({ x: -8.6, y: 3.0, z: -6.8, hx: 2.9, hy: 3.0, hz: 3.2 });
    const forgeGlow = new THREE.PointLight(0xff6b22, 9.0, 12, 1.6);
    forgeGlow.position.set(-8.0, 1.6, -6.8);
    this.group.add(forgeGlow);

    // Supporting House (Right Midground) framing the street corridor to the Gatehouse
    const h3 = house1.scene.clone(true);
    h3.position.set(9.4, 0, -7.2);
    h3.rotation.y = -Math.PI * 0.52;
    this.group.add(h3);
    this.physics.addStaticBox({ x: 9.4, y: 4.2, z: -7.2, hx: 3.7, hy: 4.2, hz: 4.2 });

    // 6. Monumental Stone Castle Gatehouse ahead (z = -22)
    const gateObj = gatehouse.scene;
    gateObj.position.copy(this.gatePos);
    this.group.add(gateObj);
    this.physics.addStaticBox({ x: -5.4, y: 5.5, z: -22.0, hx: 2.4, hy: 5.5, hz: 4.5 });
    this.physics.addStaticBox({ x: 5.4, y: 5.5, z: -22.0, hx: 2.4, hy: 5.5, hz: 4.5 });

    // Subtle turquoise arcane light behind the portcullis when locked (no flat prototype ring!)
    this.gatePortalGlow = new THREE.Mesh(
      new THREE.SphereGeometry(0.01, 4, 4),
      new THREE.MeshBasicMaterial({ color: 0x06b2b2, visible: false }),
    );
    const sealLight = new THREE.PointLight(0x06b2b2, 3.5, 9, 1.6);
    this.gatePortalGlow.add(sealLight);
    this.gatePortalGlow.position.set(0, 2.8, -21.2);
    this.gatePortalGlow.visible = !this.gateIsOpen;
    this.group.add(this.gatePortalGlow);

    if (!this.gateIsOpen) {
      this.physics.addStaticBox({ id: 'gate_blocker', x: 0, y: 2.5, z: -21.0, hx: 2.8, hy: 2.5, hz: 0.8 });
    }
    // World boundary colliders
    this.physics.addStaticBox({ x: -18, y: 4, z: 0, hx: 1, hy: 4, hz: 36 });
    this.physics.addStaticBox({ x: 18, y: 4, z: 0, hx: 1, hy: 4, hz: 36 });
    this.physics.addStaticBox({ x: 0, y: 4, z: 26, hx: 18, hy: 4, hz: 1 });
    this.physics.addStaticBox({ x: 0, y: 4, z: -36, hx: 18, hy: 4, hz: 1 });

    // 7. Street Clutter & Story Props (Wooden Cart, Poly Haven Barrels, Bucket, Warm Tavern Lanterns)
    cart.scene.position.set(-5.3, 0, 9.5);
    cart.scene.rotation.y = 0.42;
    this.group.add(cart.scene);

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
      this.group.add(t);
      this.swayTrees.push({ obj: t, baseRotZ: 0, phase: idx * 0.8 });
    });

    // Photorealistic Poly Haven Mossy Rocks, Grass & Ferns lining curbs
    const rockCoords: [number, number, number][] = [
      [-6.6, 11.2, 0.85],
      [6.4, 10.6, 0.75],
      [-7.4, -15.0, 1.1],
      [7.4, -15.2, 1.05],
    ];
    for (const [x, z, sc] of rockCoords) {
      const r = phRocks.scene.clone(true);
      r.position.set(x, 0, z);
      r.scale.setScalar(sc);
      this.group.add(r);
    }

    const grassCoords: [number, number, number][] = [
      [-5.8, 11.0, 1.4], [-5.6, 8.0, 1.3], [-5.9, 2.2, 1.3], [-5.6, -2.5, 1.4], [-5.8, -11.5, 1.5],
      [5.4, 10.2, 1.4],  [5.2, 1.4, 1.2],  [5.6, -2.8, 1.3], [5.8, -11.8, 1.4],
    ];
    for (const [x, z, sc] of grassCoords) {
      const g = phGrass.scene.clone(true);
      g.position.set(x, 0, z);
      g.rotation.y = x * 1.7 + z;
      g.scale.setScalar(sc);
      this.group.add(g);
    }

    const fernCoords: [number, number, number][] = [
      [-6.2, 10.0, 1.2], [-6.1, -1.5, 1.3], [5.6, 9.2, 1.2], [6.0, -13.0, 1.3],
    ];
    for (const [x, z, sc] of fernCoords) {
      const f = phFern.scene.clone(true);
      f.position.set(x, 0, z);
      f.rotation.y = x + z;
      f.scale.setScalar(sc);
      this.group.add(f);
    }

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
    ctx.fillStyle = '#2a180d';
    ctx.fillRect(0, 0, 512, 192);
    ctx.strokeStyle = '#d4a854';
    ctx.lineWidth = 8;
    ctx.strokeRect(8, 8, 496, 176);

    ctx.fillStyle = '#f2cc78';
    ctx.font = 'bold 42px Georgia, serif';
    ctx.textAlign = 'center';
    ctx.fillText('TAVERNA DO SABER', 256, 86);

    ctx.fillStyle = '#06b2b2';
    ctx.font = '600 22px Georgia, serif';
    ctx.fillText('⚖  ORDEM DO SABER • DIREITO DIGITAL  ⚖', 256, 140);

    const tex = new THREE.CanvasTexture(c);
    tex.colorSpace = THREE.SRGBColorSpace;
    const board = new THREE.Mesh(
      new THREE.BoxGeometry(0.14, 0.95, 3.0),
      new THREE.MeshStandardMaterial({ map: tex, roughness: 0.72, metalness: 0.1 }),
    );
    board.position.set(5.15, 3.65, 4.2);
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
    if (this.gatePortalGlow && this.gatePortalGlow.visible) {
      this.gatePortalGlow.rotation.z = elapsed * 0.5;
    }
  }
}
