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

/**
 * Helper to create a THREE.InstancedMesh from the first Mesh inside a loaded GLB,
 * cutting draw calls dramatically for repeated environment props.
 */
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

export class VillageBuilder {
  public group = new THREE.Group();
  public interactions: InteractionPoint[] = [];
  public lanternLights: { light: THREE.PointLight; baseIntensity: number; phase: number }[] = [];

  private heroReflector: Reflector | null = null;
  private wetPuddleMat: THREE.MeshStandardMaterial | null = null;
  private swayTrees: { obj: THREE.Object3D; baseRotZ: number; phase: number }[] = [];
  private gateLeftDoor: THREE.Object3D | null = null;
  private gateRightDoor: THREE.Object3D | null = null;
  private gateRuneSeal: THREE.Object3D | null = null;
  private gateOpenProgress = 0;
  private gateIsOpen = false;
  private physics: PhysicsWorld;

  public readonly tavernDoorPos = new THREE.Vector3(-9.2, 0, 5.8);
  public readonly gatePos = new THREE.Vector3(0, 0, -24.5);

  constructor(physics: PhysicsWorld) {
    this.physics = physics;
    this.group.name = 'VilaDaIniciacao';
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
    this.gateOpenProgress = gateInitiallyOpen ? 1 : 0;

    // 1. Ground terrain (2K Poly Haven Cobblestone + Earth outer plane)
    const outerGround = new THREE.Mesh(
      new THREE.PlaneGeometry(220, 220),
      materials.getPBRMaterial('mud', 30, 30, { roughness: 0.94, color: 0x5c4f3e, normalScale: 1.2 }),
    );
    outerGround.rotation.x = -Math.PI / 2;
    outerGround.position.y = -0.025;
    outerGround.receiveShadow = true;
    this.group.add(outerGround);

    const roadMat = materials.getPBRMaterial('cobblestone', 3.5, 16, {
      roughness: 0.56,
      color: 0xb8aea0,
      normalScale: 1.5,
    });
    const mainRoad = new THREE.Mesh(new THREE.PlaneGeometry(11.6, 66), roadMat);
    mainRoad.rotation.x = -Math.PI / 2;
    mainRoad.position.set(0, 0.0, -2);
    mainRoad.receiveShadow = true;
    this.group.add(mainRoad);

    const plazaMat = materials.getPBRMaterial('cobblestone', 5, 5, {
      roughness: 0.54,
      color: 0xbdb3a4,
      normalScale: 1.45,
    });
    const plaza = new THREE.Mesh(new THREE.CircleGeometry(10.6, 32), plazaMat);
    plaza.rotation.x = -Math.PI / 2;
    plaza.position.set(0, 0.008, 4);
    plaza.receiveShadow = true;
    this.group.add(plaza);

    // 2. Organic Feathered Wet Puddles + Subtle Animated Water Ripple Normal + Hero Planar Reflector
    const puddleAlpha = materials.createPuddleAlphaMap();
    const heroGeo = new THREE.CircleGeometry(1, 24);
    heroGeo.scale(2.1, 1.35, 1);
    this.heroReflector = new Reflector(heroGeo, {
      clipBias: 0.003,
      textureWidth: 384,
      textureHeight: 384,
      color: 0x5e6e7d,
    });
    this.heroReflector.rotation.x = -Math.PI / 2;
    this.heroReflector.position.set(-2.3, 0.018, 6.8);
    this.group.add(this.heroReflector);

    const rippleNor = this.createWaterRippleNormalMap();
    this.wetPuddleMat = new THREE.MeshStandardMaterial({
      color: 0x26313c,
      roughness: 0.05,
      metalness: 0.84,
      normalMap: rippleNor,
      normalScale: new THREE.Vector2(0.18, 0.18),
      alphaMap: puddleAlpha,
      transparent: true,
      opacity: 0.86,
      depthWrite: false,
    });
    const wetRim = new THREE.Mesh(new THREE.PlaneGeometry(5.8, 3.9), this.wetPuddleMat);
    wetRim.rotation.x = -Math.PI / 2;
    wetRim.position.set(-2.3, 0.022, 6.8);
    this.group.add(wetRim);

    const wetPuddleSpecs = [
      { x: 1.9, z: 14.2, sx: 4.2, sz: 2.8, rot: 0.35 },
      { x: 1.4, z: -6.2, sx: 4.6, sz: 3.1, rot: -0.4 },
      { x: -1.6, z: -15.2, sx: 3.8, sz: 2.6, rot: 0.25 },
    ];
    for (const p of wetPuddleSpecs) {
      const puddle = new THREE.Mesh(new THREE.PlaneGeometry(p.sx, p.sz), this.wetPuddleMat);
      puddle.rotation.x = -Math.PI / 2;
      puddle.rotation.z = p.rot;
      puddle.position.set(p.x, 0.02, p.z);
      puddle.receiveShadow = true;
      this.group.add(puddle);
    }

    // 3. Instanced Stone Curbs, Crossed-Card Grass Tufts, and Weathered Moss/Leaf Ground Decals
    this.buildInstancedCurbsGrassAndDecals(materials);

    // 4. Load Sculpted Mountains, Hilltop Castle, Afterlight Buildings, Optimized Props & 3-Level Tree LODs
    const [
      mountains,
      castle,
      tavern,
      houseA,
      houseB,
      gate,
      ivy,
      barrelOpt,
      crateOpt,
      lanternOpt,
      rock,
      treeLod0,
      treeLod1,
      treeLod2,
      chestOpt,
    ] = await Promise.all([
      assetLoader.load('/assets/environments/mountain_range.glb', false),
      assetLoader.load('/assets/buildings/hilltop_castle.glb', true),
      assetLoader.load('/assets/buildings/taverna_codice.glb', true, 'taverna_codice'),
      assetLoader.load('/assets/buildings/medieval_house_a.glb', true, 'medieval_house_a'),
      assetLoader.load('/assets/buildings/medieval_house_b.glb', true, 'medieval_house_b'),
      assetLoader.load('/assets/buildings/portao_privacidade.glb', true, 'portao_privacidade'),
      assetLoader.load('/assets/environments/wall_ivy.glb', false),
      assetLoader.load('/assets/environments/optimized/barrel_opt.glb', false),
      assetLoader.load('/assets/environments/optimized/crate_opt.glb', false),
      assetLoader.load('/assets/environments/optimized/lantern_opt.glb', false),
      assetLoader.load('/assets/environments/medieval_rock.glb', true),
      assetLoader.load('/assets/environments/optimized/medieval_tree_lod0.glb', true),
      assetLoader.load('/assets/environments/optimized/medieval_tree_lod1.glb', true),
      assetLoader.load('/assets/environments/optimized/medieval_tree_lod2.glb', true),
      assetLoader.load('/assets/environments/optimized/chest_opt.glb', false),
    ]);

    // Sculpted mountain horizon + distant hilltop medieval castle (matching referencia_oficial_usuario.jpg)
    mountains.scene.position.set(0, -1, 0);
    this.group.add(mountains.scene);

    castle.scene.position.set(24, 3.0, -102);
    castle.scene.rotation.y = -0.35;
    castle.scene.scale.setScalar(0.75);
    this.group.add(castle.scene);

    // Place Taverna do Códice facing East (+X) toward the village street + Carved Wooden Signboard
    const tavernObj = tavern.scene;
    tavernObj.position.set(-14.2, 0, 5.8);
    tavernObj.rotation.y = -Math.PI * 0.5;
    this.group.add(tavernObj);
    this.physics.addStaticBox({ x: -14.2, y: 3.5, z: 5.8, hx: 4.9, hy: 3.5, hz: 4.5 });
    this.addTavernSignboard();

    // Place 5 surrounding medieval houses
    const housePlacements = [
      { asset: houseA.scene, x: 13.0, z: 14.5, ry: -Math.PI * 0.5, hx: 3.9, hz: 3.4 },
      { asset: houseB.scene, x: 13.5, z: 2.5, ry: -Math.PI * 0.52, hx: 3.5, hz: 3.1 },
      { asset: houseA.scene, x: 12.8, z: -10.5, ry: -Math.PI * 0.48, hx: 3.9, hz: 3.4 },
      { asset: houseB.scene, x: -13.0, z: 17.5, ry: Math.PI * 0.5, hx: 3.5, hz: 3.1 },
      { asset: houseA.scene, x: -12.8, z: -10.0, ry: Math.PI * 0.52, hx: 3.9, hz: 3.4 },
    ];
    for (const h of housePlacements) {
      const clone = h.asset.clone(true);
      clone.position.set(h.x, 0, h.z);
      clone.rotation.y = h.ry;
      this.group.add(clone);
      this.physics.addStaticBox({ x: h.x, y: 3.2, z: h.z, hx: h.hx, hy: 3.2, hz: h.hz });
    }

    // Instanced Climbing Wall Ivy (1 draw call instead of 5!)
    const ivyInst = buildInstancedFromGLB(ivy.scene, [
      { pos: [-9.5, 0, 8.6], rotY: Math.PI * 0.5 },
      { pos: [-9.5, 0, 2.8], rotY: Math.PI * 0.5 },
      { pos: [9.4, 0, 12.2], rotY: -Math.PI * 0.5 },
      { pos: [9.8, 0, 0.8], rotY: -Math.PI * 0.5 },
      { pos: [-9.2, 0, -8.5], rotY: Math.PI * 0.5 },
    ]);
    if (ivyInst) this.group.add(ivyInst);

    // Fortified Gate of the Forest of Privacy
    const gateObj = gate.scene;
    gateObj.position.copy(this.gatePos);
    this.group.add(gateObj);

    gateObj.traverse((obj) => {
      if (obj.name === 'GateDoorLeft') this.gateLeftDoor = obj;
      if (obj.name === 'GateDoorRight') this.gateRightDoor = obj;
      if (obj.name === 'RuneSeal') this.gateRuneSeal = obj;
    });

    this.physics.addStaticBox({ x: -4.2, y: 3.6, z: -24.5, hx: 1.6, hy: 3.6, hz: 1.8 });
    this.physics.addStaticBox({ x: 4.2, y: 3.6, z: -24.5, hx: 1.6, hy: 3.6, hz: 1.8 });
    this.physics.addStaticBox({ x: -24, y: 4, z: 0, hx: 1, hy: 4, hz: 36 });
    this.physics.addStaticBox({ x: 24, y: 4, z: 0, hx: 1, hy: 4, hz: 36 });
    this.physics.addStaticBox({ x: 0, y: 4, z: 31, hx: 24, hy: 4, hz: 1 });
    this.physics.addStaticBox({ x: 0, y: 4, z: -42, hx: 24, hy: 4, hz: 1 });

    if (!this.gateIsOpen) {
      this.physics.addStaticBox({
        id: 'gate_blocker',
        x: 0,
        y: 2.5,
        z: -24.5,
        hx: 2.7,
        hy: 2.5,
        hz: 0.45,
      });
    } else {
      this.applyGateOpenPose(1);
    }

    // Instanced Optimized Props (Barrels, Crates, Rocks, Lanterns — slashing hundreds of draw calls!)
    const barrelInst = buildInstancedFromGLB(
      barrelOpt.scene,
      [
        { pos: [-9.3, 0, 9.2], scale: 1.05 },
        { pos: [-9.6, 0, 10.1], rotY: 1.1, scale: 1.05 },
        { pos: [9.0, 0, 11.5], rotY: 0.4, scale: 1.05 },
        { pos: [8.8, 0, -6.5], rotY: 2.0, scale: 1.05 },
        { pos: [-8.8, 0, -6.2], rotY: 0.8, scale: 1.05 },
      ],
      true,
    );
    if (barrelInst) this.group.add(barrelInst);

    const crateInst = buildInstancedFromGLB(
      crateOpt.scene,
      [
        { pos: [8.9, 0, 5.6], rotY: 0.3, scale: 0.95 },
        { pos: [-8.9, 0, 13.8], rotY: 0.5, scale: 0.95 },
        { pos: [8.5, 0, -13.8], rotY: 0.15, scale: 0.95 },
      ],
      true,
    );
    if (crateInst) this.group.add(crateInst);

    const rockInst = buildInstancedFromGLB(rock.scene, [
      { pos: [-10.2, 0, -23.2], rotY: 0.5, scale: 0.95 },
      { pos: [10.2, 0, -23.2], rotY: 1.8, scale: 1.05 },
      { pos: [-14.5, 0, -21.5], rotY: 2.4, scale: 1.25 },
      { pos: [14.5, 0, -21.5], rotY: 0.9, scale: 1.15 },
      { pos: [-11.2, 0, 24.0], rotY: 3.1, scale: 0.85 },
      { pos: [11.2, 0, 23.5], rotY: 1.2, scale: 0.9 },
    ]);
    if (rockInst) this.group.add(rockInst);

    // Optimized Treasure Chest near Tavern porch
    const chestObj = chestOpt.scene;
    chestObj.position.set(-9.1, 0, 2.2);
    chestObj.rotation.y = Math.PI * 0.4;
    chestObj.scale.setScalar(1.1);
    this.group.add(chestObj);

    // Instanced Street Lantern Posts + Instanced Optimized Lanterns + Warm Point Lights + Glow Halos
    const lanternSpots: [number, number][] = [
      [-6.8, 15.5],
      [6.8, 15.5],
      [-7.4, 6.0],
      [7.2, 4.5],
      [-6.8, -8.5],
      [6.8, -8.5],
      [-4.2, -21.8],
      [4.2, -21.8],
    ];
    const postMat = materials.getPBRMaterial('wood_planks', 1, 2, { color: 0x3f2a1b, roughness: 0.86 });
    const postInst = new THREE.InstancedMesh(
      new THREE.CylinderGeometry(0.08, 0.11, 3.2, 8),
      postMat,
      lanternSpots.length,
    );
    const armInst = new THREE.InstancedMesh(
      new THREE.BoxGeometry(0.7, 0.08, 0.08),
      postMat,
      lanternSpots.length,
    );
    const dummy = new THREE.Object3D();
    const lanternTransforms: { pos: [number, number, number]; scale: number }[] = [];

    lanternSpots.forEach(([x, z], idx) => {
      const dir = x < 0 ? 1 : -1;
      dummy.position.set(x, 1.6, z);
      dummy.rotation.set(0, 0, 0);
      dummy.scale.setScalar(1);
      dummy.updateMatrix();
      postInst.setMatrixAt(idx, dummy.matrix);

      dummy.position.set(x + dir * 0.32, 3.05, z);
      dummy.updateMatrix();
      armInst.setMatrixAt(idx, dummy.matrix);

      lanternTransforms.push({ pos: [x + dir * 0.62, 2.58, z], scale: 1.15 });

      const glowPos = new THREE.Vector3(x + dir * 0.62, 2.74, z);
      const light = new THREE.PointLight(0xff9f45, 7.2, 15, 1.6);
      light.position.copy(glowPos);
      this.group.add(light);
      this.lanternLights.push({ light, baseIntensity: 7.2, phase: idx * 1.3 });
      atmosphere.addLanternHalo(glowPos, false, 1.55);
    });
    postInst.instanceMatrix.needsUpdate = true;
    armInst.instanceMatrix.needsUpdate = true;
    this.group.add(postInst);
    this.group.add(armInst);

    const lanternInst = buildInstancedFromGLB(lanternOpt.scene, lanternTransforms, false);
    if (lanternInst) this.group.add(lanternInst);

    // 3-Level THREE.LOD Organic Branching Medieval Trees with gentle wind sway
    const treeCoords: [number, number, number][] = [
      [-18, 22, 1.15],
      [18, 22, 1.25],
      [-20, -2, 1.3],
      [20, -4, 1.1],
      [-17, -18, 1.3],
      [17, -18, 1.25],
      [-11, -30, 1.35],
      [-4.5, -33, 1.45],
      [5, -34, 1.4],
      [12, -30, 1.3],
      [0, -39, 1.55],
      [-16, -36, 1.45],
      [16, -36, 1.35],
    ];
    treeCoords.forEach(([x, z, sc], idx) => {
      const lod = new THREE.LOD();
      lod.addLevel(treeLod0.scene.clone(true), 0);
      lod.addLevel(treeLod1.scene.clone(true), 22);
      lod.addLevel(treeLod2.scene.clone(true), 42);
      lod.position.set(x, 0, z);
      lod.rotation.y = (x * 13 + z * 7) % 6.28;
      lod.scale.setScalar(sc);
      this.group.add(lod);
      this.swayTrees.push({ obj: lod, baseRotZ: 0, phase: idx * 0.9 });
    });

    this.interactions = [
      {
        id: 'enter_tavern',
        label: 'Entrar na Taverna do Códice',
        position: this.tavernDoorPos.clone(),
        radius: 4.8,
      },
      {
        id: 'gate_privacy',
        label: this.gateIsOpen
          ? 'Passagem Aberta — Floresta da Privacidade'
          : 'Portão da Floresta da Privacidade',
        position: new THREE.Vector3(0, 0, -22.2),
        radius: 4.8,
      },
    ];

    scene.add(this.group);
  }

  private addTavernSignboard(): void {
    // High-resolution carved wooden signboard "TAVERNA DO SABER" above Tavern entrance
    const c = document.createElement('canvas');
    c.width = 512;
    c.height = 192;
    const ctx = c.getContext('2d')!;
    ctx.fillStyle = '#2d1c11';
    ctx.fillRect(0, 0, 512, 192);
    ctx.strokeStyle = '#c89e52';
    ctx.lineWidth = 8;
    ctx.strokeRect(8, 8, 496, 176);

    ctx.fillStyle = '#e8c474';
    ctx.font = 'bold 42px Georgia, serif';
    ctx.textAlign = 'center';
    ctx.fillText('TAVERNA DO SABER', 256, 86);

    ctx.fillStyle = '#06b2b2';
    ctx.font = '600 22px Georgia, serif';
    ctx.fillText('⚖  ORDEM DO SABER • DIREITO DIGITAL  ⚖', 256, 138);

    const tex = new THREE.CanvasTexture(c);
    tex.colorSpace = THREE.SRGBColorSpace;
    const board = new THREE.Mesh(
      new THREE.BoxGeometry(0.14, 0.92, 3.1),
      new THREE.MeshStandardMaterial({ map: tex, roughness: 0.72, metalness: 0.1 }),
    );
    board.position.set(-9.28, 3.05, 5.8);
    this.group.add(board);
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
    tex.repeat.set(3, 3);
    return tex;
  }

  private buildInstancedCurbsGrassAndDecals(materials: MaterialLibrary): void {
    // 1. Stone curb blocks (1 draw call)
    const curbGeo = new THREE.BoxGeometry(0.45, 0.22, 1.15);
    const curbMat = materials.getPBRMaterial('stone_wall', 1, 1, {
      roughness: 0.92,
      color: 0x9b9286,
      normalScale: 1.1,
    });
    const curbPositions: [number, number, number][] = [];
    for (let z = -22; z <= 26; z += 1.25) {
      if (z > -2.5 && z < 10.5) continue;
      curbPositions.push([-5.85, 0.08, z]);
      curbPositions.push([5.85, 0.08, z]);
    }
    const curbInst = new THREE.InstancedMesh(curbGeo, curbMat, curbPositions.length);
    curbInst.receiveShadow = true;
    const dummy = new THREE.Object3D();
    curbPositions.forEach(([x, y, z], i) => {
      dummy.position.set(x, y, z);
      dummy.rotation.set(0, ((i * 19) % 7 - 3) * 0.03, 0);
      dummy.scale.set(1, 0.85 + ((i * 13) % 5) * 0.08, 1);
      dummy.updateMatrix();
      curbInst.setMatrixAt(i, dummy.matrix);
    });
    curbInst.instanceMatrix.needsUpdate = true;
    this.group.add(curbInst);

    // 2. Organic crossed-card alpha-tested wild grass tufts (1 draw call)
    const grassCanvas = document.createElement('canvas');
    grassCanvas.width = 128;
    grassCanvas.height = 128;
    const gctx = grassCanvas.getContext('2d')!;
    gctx.clearRect(0, 0, 128, 128);
    for (let b = 0; b < 22; b++) {
      const bx = 18 + (b / 21) * 92 + Math.sin(b * 3.1) * 6;
      const bh = 55 + ((b * 17) % 52);
      const lean = Math.sin(b * 2.3) * 18;
      gctx.strokeStyle = b % 3 === 0 ? '#55642e' : b % 2 === 0 ? '#3f5226' : '#2f401d';
      gctx.lineWidth = 3.5;
      gctx.lineCap = 'round';
      gctx.beginPath();
      gctx.moveTo(bx, 128);
      gctx.quadraticCurveTo(bx + lean * 0.4, 128 - bh * 0.55, bx + lean, 128 - bh);
      gctx.stroke();
    }
    const grassTex = new THREE.CanvasTexture(grassCanvas);
    grassTex.colorSpace = THREE.SRGBColorSpace;

    const p1 = new THREE.PlaneGeometry(0.75, 0.58);
    p1.translate(0, 0.28, 0);
    const p2 = new THREE.PlaneGeometry(0.75, 0.58);
    p2.rotateY(Math.PI / 2);
    p2.translate(0, 0.28, 0);
    const grassGeo = new THREE.BufferGeometry();
    const pos1 = p1.attributes.position.array as Float32Array;
    const pos2 = p2.attributes.position.array as Float32Array;
    const uv1 = p1.attributes.uv.array as Float32Array;
    const uv2 = p2.attributes.uv.array as Float32Array;
    const mergedPos = new Float32Array(pos1.length + pos2.length);
    mergedPos.set(pos1, 0);
    mergedPos.set(pos2, pos1.length);
    const mergedUv = new Float32Array(uv1.length + uv2.length);
    mergedUv.set(uv1, 0);
    mergedUv.set(uv2, uv1.length);
    const idx1 = Array.from(p1.index!.array);
    const idx2 = Array.from(p2.index!.array).map((v) => v + 4);
    grassGeo.setAttribute('position', new THREE.BufferAttribute(mergedPos, 3));
    grassGeo.setAttribute('uv', new THREE.BufferAttribute(mergedUv, 2));
    grassGeo.setIndex([...idx1, ...idx2]);
    grassGeo.computeVertexNormals();

    const grassMat = new THREE.MeshStandardMaterial({
      map: grassTex,
      alphaTest: 0.35,
      side: THREE.DoubleSide,
      roughness: 0.9,
      metalness: 0.0,
    });
    const grassCount = 160;
    const grassInst = new THREE.InstancedMesh(grassGeo, grassMat, grassCount);
    grassInst.receiveShadow = true;
    for (let i = 0; i < grassCount; i++) {
      const side = i % 2 === 0 ? -1 : 1;
      const z = -23 + ((i * 7.31) % 48);
      const offset = 6.15 + ((i * 1.93) % 4.6);
      dummy.position.set(side * offset, -0.02, z);
      dummy.rotation.set(0, (i * 2.1) % 6.28, 0);
      const sc = 0.75 + ((i * 11) % 7) * 0.14;
      dummy.scale.set(sc, sc, sc);
      dummy.updateMatrix();
      grassInst.setMatrixAt(i, dummy.matrix);
    }
    grassInst.instanceMatrix.needsUpdate = true;
    this.group.add(grassInst);

    // 3. Weathered Moss / Dampness & Fallen Autumn Leaf Ground Decals (1 draw call!)
    const decalCanvas = document.createElement('canvas');
    decalCanvas.width = 128;
    decalCanvas.height = 128;
    const dctx = decalCanvas.getContext('2d')!;
    const dg = dctx.createRadialGradient(64, 64, 8, 64, 64, 58);
    dg.addColorStop(0, 'rgba(34, 44, 24, 0.55)');
    dg.addColorStop(0.6, 'rgba(42, 36, 22, 0.25)');
    dg.addColorStop(1, 'rgba(0,0,0,0)');
    dctx.fillStyle = dg;
    dctx.fillRect(0, 0, 128, 128);
    const decalMat = new THREE.MeshStandardMaterial({
      map: new THREE.CanvasTexture(decalCanvas),
      transparent: true,
      depthWrite: false,
      roughness: 0.92,
    });
    const decalGeo = new THREE.PlaneGeometry(2.6, 2.6);
    decalGeo.rotateX(-Math.PI / 2);
    const decalCount = 24;
    const decalInst = new THREE.InstancedMesh(decalGeo, decalMat, decalCount);
    for (let i = 0; i < decalCount; i++) {
      const side = i % 2 === 0 ? -1 : 1;
      dummy.position.set(side * (4.6 + (i % 3) * 0.9), 0.014, -20 + i * 1.95);
      dummy.rotation.set(0, i * 1.3, 0);
      dummy.scale.setScalar(0.8 + (i % 4) * 0.25);
      dummy.updateMatrix();
      decalInst.setMatrixAt(i, dummy.matrix);
    }
    decalInst.instanceMatrix.needsUpdate = true;
    this.group.add(decalInst);
  }

  public openGate(): void {
    if (this.gateIsOpen) return;
    this.gateIsOpen = true;
    this.physics.removeColliderById('gate_blocker');
    const gateInt = this.interactions.find((i) => i.id === 'gate_privacy');
    if (gateInt) gateInt.label = 'Avançar para a Floresta da Privacidade';
  }

  private applyGateOpenPose(t: number): void {
    const eased = 1 - Math.pow(1 - t, 3);
    if (this.gateLeftDoor) this.gateLeftDoor.rotation.y = -eased * 1.48;
    if (this.gateRightDoor) this.gateRightDoor.rotation.y = eased * 1.48;
    if (this.gateRuneSeal) {
      this.gateRuneSeal.visible = t < 0.2;
    }
  }

  public update(dt: number, elapsed: number): void {
    for (const l of this.lanternLights) {
      l.light.intensity = l.baseIntensity + Math.sin(elapsed * 7.5 + l.phase) * 0.85;
    }

    // Subtle animated water ripple drift on wet puddles
    if (this.wetPuddleMat?.normalMap) {
      this.wetPuddleMat.normalMap.offset.set(elapsed * 0.018, elapsed * 0.012);
    }

    for (const t of this.swayTrees) {
      t.obj.rotation.z = t.baseRotZ + Math.sin(elapsed * 1.15 + t.phase) * 0.018;
    }

    if (this.gateIsOpen && this.gateOpenProgress < 1) {
      this.gateOpenProgress = Math.min(1, this.gateOpenProgress + dt * 0.65);
      this.applyGateOpenPose(this.gateOpenProgress);
    }

    if (this.gateRuneSeal && this.gateRuneSeal.visible) {
      this.gateRuneSeal.position.y = Math.sin(elapsed * 2.4) * 0.08;
    }
  }
}
