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

export class VillageBuilder {
  public group = new THREE.Group();
  public interactions: InteractionPoint[] = [];
  public lanternLights: { light: THREE.PointLight; baseIntensity: number; phase: number }[] = [];

  private heroReflector: Reflector | null = null;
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

    // 1. Ground terrain (Mud/Earth outer plane + Cobblestone main street & plaza)
    const outerGround = new THREE.Mesh(
      new THREE.PlaneGeometry(220, 220),
      materials.getPBRMaterial('mud', 30, 30, { roughness: 0.94, color: 0x5c4f3e, normalScale: 1.2 }),
    );
    outerGround.rotation.x = -Math.PI / 2;
    outerGround.position.y = -0.025;
    outerGround.receiveShadow = true;
    this.group.add(outerGround);

    const roadMat = materials.getPBRMaterial('cobblestone', 3.5, 16, {
      roughness: 0.58,
      color: 0xb8aea0,
      normalScale: 1.45,
    });
    const mainRoad = new THREE.Mesh(new THREE.PlaneGeometry(11.6, 66), roadMat);
    mainRoad.rotation.x = -Math.PI / 2;
    mainRoad.position.set(0, 0.0, -2);
    mainRoad.receiveShadow = true;
    this.group.add(mainRoad);

    const plazaMat = materials.getPBRMaterial('cobblestone', 5, 5, {
      roughness: 0.56,
      color: 0xbdb3a4,
      normalScale: 1.4,
    });
    const plaza = new THREE.Mesh(new THREE.CircleGeometry(10.6, 32), plazaMat);
    plaza.rotation.x = -Math.PI / 2;
    plaza.position.set(0, 0.008, 4);
    plaza.receiveShadow = true;
    this.group.add(plaza);

    // 2. Organic Feathered Wet Puddles + Hero Planar Reflector (no sharp geometric ovals!)
    const puddleAlpha = materials.createPuddleAlphaMap();
    const heroGeo = new THREE.CircleGeometry(1, 28);
    heroGeo.scale(2.1, 1.35, 1);
    this.heroReflector = new Reflector(heroGeo, {
      clipBias: 0.003,
      textureWidth: 512,
      textureHeight: 512,
      color: 0x5e6e7d,
    });
    this.heroReflector.rotation.x = -Math.PI / 2;
    this.heroReflector.position.set(-2.3, 0.018, 6.8);
    this.group.add(this.heroReflector);

    // Soft dark wet-cobble feather rim around the hero reflector so edges blend seamlessly
    const wetPuddleMat = new THREE.MeshStandardMaterial({
      color: 0x26313c,
      roughness: 0.05,
      metalness: 0.82,
      alphaMap: puddleAlpha,
      transparent: true,
      opacity: 0.86,
      depthWrite: false,
    });
    const wetRim = new THREE.Mesh(new THREE.PlaneGeometry(5.8, 3.9), wetPuddleMat);
    wetRim.rotation.x = -Math.PI / 2;
    wetRim.position.set(-2.3, 0.022, 6.8);
    this.group.add(wetRim);

    const wetPuddleSpecs = [
      { x: 1.9, z: 14.2, sx: 4.2, sz: 2.8, rot: 0.35 },
      { x: 1.4, z: -6.2, sx: 4.6, sz: 3.1, rot: -0.4 },
      { x: -1.6, z: -15.2, sx: 3.8, sz: 2.6, rot: 0.25 },
    ];
    for (const p of wetPuddleSpecs) {
      const puddle = new THREE.Mesh(new THREE.PlaneGeometry(p.sx, p.sz), wetPuddleMat);
      puddle.rotation.x = -Math.PI / 2;
      puddle.rotation.z = p.rot;
      puddle.position.set(p.x, 0.02, p.z);
      puddle.receiveShadow = true;
      this.group.add(puddle);
    }

    // 3. Instanced Carved Stone Road Curbs + Wild Grass Tufts (2 draw calls total!)
    this.buildInstancedCurbsAndGrass(materials);

    // 4. Load Sculpted Alpine Mountain Range, Afterlight Buildings, Ivy & Props
    const [
      mountains,
      tavern,
      houseA,
      houseB,
      gate,
      ivy,
      barrel,
      crate,
      lantern,
      rock,
      tree,
      chest,
    ] = await Promise.all([
      assetLoader.load('/assets/environments/mountain_range.glb', false),
      assetLoader.load('/assets/buildings/taverna_codice.glb', true, 'taverna_codice'),
      assetLoader.load('/assets/buildings/medieval_house_a.glb', true, 'medieval_house_a'),
      assetLoader.load('/assets/buildings/medieval_house_b.glb', true, 'medieval_house_b'),
      assetLoader.load('/assets/buildings/portao_privacidade.glb', true, 'portao_privacidade'),
      assetLoader.load('/assets/environments/wall_ivy.glb', false),
      assetLoader.load('/assets/environments/barrel/wine_barrel_01_1k.gltf', false),
      assetLoader.load('/assets/environments/crate/wooden_crate_01_1k.gltf', false),
      assetLoader.load('/assets/environments/lantern/Lantern_01_1k.gltf', false),
      assetLoader.load('/assets/environments/medieval_rock.glb', true),
      assetLoader.load('/assets/environments/medieval_tree.glb', true),
      assetLoader.load('/assets/environments/chest/treasure_chest_1k.gltf', false),
    ]);

    // Sculpted mountain horizon ring (replaces primitive cones)
    mountains.scene.position.set(0, -1, 0);
    this.group.add(mountains.scene);

    // Place Taverna do Códice on West side of central plaza facing East (+X) toward the street
    const tavernObj = tavern.scene;
    tavernObj.position.set(-14.2, 0, 5.8);
    tavernObj.rotation.y = -Math.PI * 0.5;
    this.group.add(tavernObj);
    this.physics.addStaticBox({ x: -14.2, y: 3.5, z: 5.8, hx: 4.9, hy: 3.5, hz: 4.5 });

    // Place 5 surrounding medieval houses framing the cobbled street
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

    // Climbing Wall Ivy clusters on Tavern and House stone walls
    const ivyPlacements: [number, number, number, number][] = [
      [-9.5, 0, 8.6, Math.PI * 0.5],
      [-9.5, 0, 2.8, Math.PI * 0.5],
      [9.4, 0, 12.2, -Math.PI * 0.5],
      [9.8, 0, 0.8, -Math.PI * 0.5],
      [-9.2, 0, -8.5, Math.PI * 0.5],
    ];
    for (const [x, y, z, ry] of ivyPlacements) {
      const iv = ivy.scene.clone(true);
      iv.position.set(x, y, z);
      iv.rotation.y = ry;
      this.group.add(iv);
    }

    // Place Fortified Gate of the Forest of Privacy at North end (z = -24.5)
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

    // Disable shadow casting on small high-poly decorative props to save draw calls
    const disableShadowCast = (o: THREE.Object3D) => {
      o.traverse((c) => {
        if (c instanceof THREE.Mesh) c.castShadow = false;
      });
    };
    disableShadowCast(lantern.scene);

    // Barrels & Crates clusters
    const barrelCoords: [number, number, number][] = [
      [-9.3, 0, 9.2],
      [-9.6, 0, 10.1],
      [9.0, 0, 11.5],
      [8.8, 0, -6.5],
      [-8.8, 0, -6.2],
    ];
    for (const [x, y, z] of barrelCoords) {
      const b = barrel.scene.clone(true);
      b.position.set(x, y, z);
      b.scale.setScalar(1.05);
      this.group.add(b);
    }

    const crateCoords: [number, number, number, number][] = [
      [8.9, 0, 5.6, 0.3],
      [-8.9, 0, 13.8, 0.5],
      [8.5, 0, -13.8, 0.15],
    ];
    for (const [x, y, z, ry] of crateCoords) {
      const c = crate.scene.clone(true);
      c.position.set(x, y, z);
      c.rotation.y = ry;
      c.scale.setScalar(0.95);
      this.group.add(c);
    }

    const chestObj = chest.scene;
    chestObj.position.set(-9.1, 0, 2.2);
    chestObj.rotation.y = Math.PI * 0.4;
    chestObj.scale.setScalar(1.1);
    this.group.add(chestObj);

    // Street Lantern Posts + Warm Point Lights + Atmospheric Glow Halos
    const postMat = materials.getPBRMaterial('wood_planks', 1, 2, { color: 0x3f2a1b, roughness: 0.86 });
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
    lanternSpots.forEach(([x, z], idx) => {
      const post = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.11, 3.2, 8), postMat);
      post.position.set(x, 1.6, z);
      post.castShadow = true;
      this.group.add(post);

      const arm = new THREE.Mesh(new THREE.BoxGeometry(0.7, 0.08, 0.08), postMat);
      const dir = x < 0 ? 1 : -1;
      arm.position.set(x + dir * 0.32, 3.05, z);
      this.group.add(arm);

      const lObj = lantern.scene.clone(true);
      lObj.position.set(x + dir * 0.62, 2.58, z);
      lObj.scale.setScalar(1.15);
      this.group.add(lObj);

      const glowPos = new THREE.Vector3(x + dir * 0.62, 2.74, z);
      const light = new THREE.PointLight(0xff9f45, 7.2, 15, 1.6);
      light.position.copy(glowPos);
      this.group.add(light);
      this.lanternLights.push({ light, baseIntensity: 7.2, phase: idx * 1.3 });
      atmosphere.addLanternHalo(glowPos, false, 1.55);
    });

    // Organic Branching Medieval Trees with gentle wind sway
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
      const t = tree.scene.clone(true);
      t.position.set(x, 0, z);
      t.rotation.y = (x * 13 + z * 7) % 6.28;
      t.scale.setScalar(sc);
      this.group.add(t);
      this.swayTrees.push({ obj: t, baseRotZ: 0, phase: idx * 0.9 });
    });

    // Sculpted Rocks bordering road edges & gate walls
    const rockCoords: [number, number, number][] = [
      [-10.2, -23.2, 0.95],
      [10.2, -23.2, 1.05],
      [-14.5, -21.5, 1.25],
      [14.5, -21.5, 1.15],
      [-11.2, 24.0, 0.85],
      [11.2, 23.5, 0.9],
    ];
    for (const [x, z, sc] of rockCoords) {
      const r = rock.scene.clone(true);
      r.position.set(x, 0, z);
      r.rotation.y = x + z;
      r.scale.setScalar(sc);
      this.group.add(r);
    }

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

  private buildInstancedCurbsAndGrass(materials: MaterialLibrary): void {
    // 1. Stone curb blocks lining both edges of the cobblestone road (1 draw call!)
    const curbGeo = new THREE.BoxGeometry(0.45, 0.22, 1.15);
    const curbMat = materials.getPBRMaterial('stone_wall', 1, 1, {
      roughness: 0.92,
      color: 0x9b9286,
      normalScale: 1.1,
    });
    const curbPositions: [number, number, number][] = [];
    for (let z = -22; z <= 26; z += 1.25) {
      // Skip central plaza opening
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

    // 2. Organic crossed-card alpha-tested wild grass tufts along curbs and foundations (1 draw call!)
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

    // Crossed double-quad tuft geometry (2 intersecting planes)
    const p1 = new THREE.PlaneGeometry(0.75, 0.58);
    p1.translate(0, 0.28, 0);
    const p2 = new THREE.PlaneGeometry(0.75, 0.58);
    p2.rotateY(Math.PI / 2);
    p2.translate(0, 0.28, 0);

    // Merge p1 and p2 into a single BufferGeometry for InstancedMesh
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

    // Subtle organic wind sway on trees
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
