import * as THREE from 'three';
import { Reflector } from 'three/examples/jsm/objects/Reflector.js';
import { AssetLoader } from '@/characters/AssetLoader';
import { MaterialLibrary } from '@/rendering/MaterialLibrary';
import { PhysicsWorld } from '@/physics/PhysicsWorld';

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

  public async build(
    scene: THREE.Scene,
    assetLoader: AssetLoader,
    materials: MaterialLibrary,
    gateInitiallyOpen: boolean,
  ): Promise<void> {
    this.gateIsOpen = gateInitiallyOpen;
    this.gateOpenProgress = gateInitiallyOpen ? 1 : 0;

    // 1. Ground terrain (Mud/Earth outer plane + Cobblestone main street & plaza)
    const outerGround = new THREE.Mesh(
      new THREE.PlaneGeometry(200, 200),
      materials.getPBRMaterial('mud', 28, 28, { roughness: 0.94, color: 0x6c5e4b, normalScale: 1.1 }),
    );
    outerGround.rotation.x = -Math.PI / 2;
    outerGround.position.y = -0.02;
    outerGround.receiveShadow = true;
    this.group.add(outerGround);

    // Main cobblestone avenue from south spawn (z=28) to north gate (z=-32)
    const roadMat = materials.getPBRMaterial('cobblestone', 3.5, 16, {
      roughness: 0.62,
      color: 0xc2b8ac,
      normalScale: 1.35,
    });
    const mainRoad = new THREE.Mesh(new THREE.PlaneGeometry(11.5, 66), roadMat);
    mainRoad.rotation.x = -Math.PI / 2;
    mainRoad.position.set(0, 0.0, -2);
    mainRoad.receiveShadow = true;
    this.group.add(mainRoad);

    // Village central square in front of the Tavern
    const plazaMat = materials.getPBRMaterial('cobblestone', 5, 5, {
      roughness: 0.60,
      color: 0xc7bdb0,
      normalScale: 1.3,
    });
    const plaza = new THREE.Mesh(new THREE.CircleGeometry(10.5, 28), plazaMat);
    plaza.rotation.x = -Math.PI / 2;
    plaza.position.set(0, 0.01, 4);
    plaza.receiveShadow = true;
    this.group.add(plaza);

    // 2. Hero Planar Reflective Puddle + Wet HDRI-Reflective Puddles on cobblestone street
    const heroPuddleGeo = new THREE.CircleGeometry(1, 24);
    heroPuddleGeo.scale(2.3, 1.5, 1);
    const heroReflector = new Reflector(heroPuddleGeo, {
      clipBias: 0.003,
      textureWidth: 512,
      textureHeight: 512,
      color: 0x6f7d8a,
    });
    heroReflector.rotation.x = -Math.PI / 2;
    heroReflector.position.set(-2.2, 0.024, 7.2);
    this.group.add(heroReflector);

    const wetPuddleMat = new THREE.MeshStandardMaterial({
      color: 0x3b4856,
      roughness: 0.06,
      metalness: 0.85,
      transparent: true,
      opacity: 0.72,
    });
    const wetPuddleSpecs = [
      { x: 1.8, z: 14.5, rx: 1.9, rz: 1.2 },
      { x: 1.2, z: -6.5, rx: 2.0, rz: 1.3 },
      { x: -1.4, z: -15.0, rx: 1.7, rz: 1.1 },
    ];
    for (const p of wetPuddleSpecs) {
      const geo = new THREE.CircleGeometry(1, 20);
      geo.scale(p.rx, p.rz, 1);
      const puddle = new THREE.Mesh(geo, wetPuddleMat);
      puddle.rotation.x = -Math.PI / 2;
      puddle.position.set(p.x, 0.022, p.z);
      puddle.receiveShadow = true;
      this.group.add(puddle);
    }

    // 3. Distant Mountain Ring for atmospheric depth
    this.buildDistantMountains();

    // 4. Load Buildings (Taverna do Códice + 5 Half-Timbered Houses + Fortified Gate)
    const [tavern, houseA, houseB, gate] = await Promise.all([
      assetLoader.load('/assets/buildings/taverna_codice.glb', true),
      assetLoader.load('/assets/buildings/medieval_house_a.glb', true),
      assetLoader.load('/assets/buildings/medieval_house_b.glb', true),
      assetLoader.load('/assets/buildings/portao_privacidade.glb', true),
    ]);

    // Place Taverna do Códice on West side of central plaza facing East (+X)
    const tavernObj = tavern.scene;
    tavernObj.position.set(-14.2, 0, 5.8);
    tavernObj.rotation.y = Math.PI * 0.5;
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

    // Place Fortified Gate of the Forest of Privacy at North end (z = -24.5)
    const gateObj = gate.scene;
    gateObj.position.copy(this.gatePos);
    this.group.add(gateObj);

    gateObj.traverse((obj) => {
      if (obj.name === 'GateDoorLeft') this.gateLeftDoor = obj;
      if (obj.name === 'GateDoorRight') this.gateRightDoor = obj;
      if (obj.name === 'RuneSeal') this.gateRuneSeal = obj;
    });

    // Gate flanking towers colliders (always solid) + perimeter stone walls
    this.physics.addStaticBox({ x: -4.2, y: 3.6, z: -24.5, hx: 1.6, hy: 3.6, hz: 1.8 });
    this.physics.addStaticBox({ x: 4.2, y: 3.6, z: -24.5, hx: 1.6, hy: 3.6, hz: 1.8 });
    // Invisible world boundaries around the village perimeter
    this.physics.addStaticBox({ x: -24, y: 4, z: 0, hx: 1, hy: 4, hz: 36 });
    this.physics.addStaticBox({ x: 24, y: 4, z: 0, hx: 1, hy: 4, hz: 36 });
    this.physics.addStaticBox({ x: 0, y: 4, z: 31, hx: 24, hy: 4, hz: 1 });
    this.physics.addStaticBox({ x: 0, y: 4, z: -42, hx: 24, hy: 4, hz: 1 });

    // Gate passage blocker (removed when unlocked & opened)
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

    // 5. Load Poly Haven CC0 Props (Barrels, Crates, Lanterns, Rocks, Trees, Chest)
    const [barrel, crate, lantern, rock, tree, chest] = await Promise.all([
      assetLoader.load('/assets/environments/barrel/wine_barrel_01_1k.gltf', false),
      assetLoader.load('/assets/environments/crate/wooden_crate_01_1k.gltf', false),
      assetLoader.load('/assets/environments/lantern/Lantern_01_1k.gltf', false),
      assetLoader.load('/assets/environments/medieval_rock.glb', true),
      assetLoader.load('/assets/environments/medieval_tree.glb', false),
      assetLoader.load('/assets/environments/chest/treasure_chest_1k.gltf', false),
    ]);

    // Barrels & Crates clusters along house walls
    const barrelCoords: [number, number, number][] = [
      [-9.3, 0, 9.2],
      [-9.6, 0, 10.1],
      [-8.7, 0, 9.7],
      [9.0, 0, 11.5],
      [9.4, 0, 12.4],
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
      [9.2, 0, 4.7, -0.2],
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

    // Treasure chest near the tavern porch
    const chestObj = chest.scene;
    chestObj.position.set(-9.1, 0, 2.2);
    chestObj.rotation.y = Math.PI * 0.4;
    chestObj.scale.setScalar(1.1);
    this.group.add(chestObj);

    // Street Lantern Posts with real Poly Haven Lantern_01 + Warm Point Lights
    const postMat = materials.getPBRMaterial('wood_planks', 1, 2, { color: 0x4a3322, roughness: 0.85 });
    const lanternSpots: [number, number][] = [
      [-6.8, 15.5],
      [6.8, 15.5],
      [-7.4, 6.0], // right outside Tavern entrance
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

      const light = new THREE.PointLight(0xffa44c, 6.5, 14, 1.6);
      light.position.set(x + dir * 0.62, 2.75, z);
      this.group.add(light);
      this.lanternLights.push({ light, baseIntensity: 6.5, phase: idx * 1.3 });
    });

    // Natural Trees framing village edges and the Forest of Privacy beyond the gate
    const treeCoords: [number, number, number][] = [
      [-18, 22, 1.15],
      [18, 22, 1.25],
      [-20, -2, 1.3],
      [20, -4, 1.1],
      [-18, -18, 1.35],
      [18, -18, 1.2],
      [-12, -31, 1.4],
      [-5, -34, 1.5],
      [5, -35, 1.45],
      [12, -31, 1.35],
      [0, -39, 1.6],
      [-16, -36, 1.5],
      [16, -36, 1.4],
    ];
    for (const [x, z, sc] of treeCoords) {
      const t = tree.scene.clone(true);
      t.position.set(x, 0, z);
      t.rotation.y = (x * 13 + z * 7) % 6.28;
      t.scale.setScalar(sc);
      this.group.add(t);
    }

    // Natural Rocks bordering road edges & gate walls
    const rockCoords: [number, number, number][] = [
      [-10.5, -23.5, 0.9],
      [10.5, -23.5, 1.0],
      [-15.5, -22.0, 1.3],
      [15.5, -22.0, 1.2],
      [-11.5, 24.5, 0.8],
      [11.5, 24.0, 0.9],
    ];
    for (const [x, z, sc] of rockCoords) {
      const r = rock.scene.clone(true);
      r.position.set(x, 0, z);
      r.rotation.y = x + z;
      r.scale.setScalar(sc);
      this.group.add(r);
    }

    // Register Interaction Points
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

  private buildDistantMountains(): void {
    const mMat = new THREE.MeshStandardMaterial({
      color: 0x3b3544,
      roughness: 0.96,
      metalness: 0.0,
      flatShading: true,
    });
    const peaks = 18;
    for (let i = 0; i < peaks; i++) {
      const angle = (i / peaks) * Math.PI * 2;
      const dist = 110 + (i % 3) * 18;
      const h = 26 + ((i * 19) % 28);
      const r = 24 + ((i * 11) % 16);
      const cone = new THREE.Mesh(new THREE.ConeGeometry(r, h, 7), mMat);
      cone.position.set(Math.cos(angle) * dist, h * 0.42, Math.sin(angle) * dist);
      cone.rotation.y = i;
      this.group.add(cone);
    }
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
    // Subtle lantern flame flicker
    for (const l of this.lanternLights) {
      l.light.intensity = l.baseIntensity + Math.sin(elapsed * 7.5 + l.phase) * 0.75;
    }

    // Animate gate opening smoothly
    if (this.gateIsOpen && this.gateOpenProgress < 1) {
      this.gateOpenProgress = Math.min(1, this.gateOpenProgress + dt * 0.65);
      this.applyGateOpenPose(this.gateOpenProgress);
    }

    // Gentle pulse on runic seal while locked
    if (this.gateRuneSeal && this.gateRuneSeal.visible) {
      this.gateRuneSeal.position.y = Math.sin(elapsed * 2.4) * 0.08;
    }
  }
}
