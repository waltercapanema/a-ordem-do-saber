/**
 * A Ordem do Saber — Visual R&D Lab
 * Shared 30m x 30m Experimental Medieval Scene Factory
 * Used identically by LAB A (WebGL 2) and LAB B (WebGPURenderer + TSL) so all
 * comparisons, 1080p renders, and A/B experiments use the EXACT same geometry,
 * camera, lighting, PBR materials, Cycles UV2 lightmap, and @dgreenheck/ez-tree vegetation.
 */
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { Tree } from '@dgreenheck/ez-tree';

export interface ExperimentFlags {
  hdri: boolean;
  lightmap: boolean;
  lightProbe: boolean;
  ao: boolean;
  contactShadows: boolean;
  volumetric: boolean;
  aerialFog: boolean;
  reflections: boolean;
  pbr: boolean;
  vegetation: boolean;
  postfx: boolean;
}

export interface LabSceneHandles {
  scene: THREE.Scene;
  camera: THREE.PerspectiveCamera;
  sunLight: THREE.DirectionalLight;
  hemiLight: THREE.HemisphereLight;
  lightProbe: THREE.LightProbe;
  envTexture: THREE.Texture | null;
  flags: ExperimentFlags;
  setExperiment: (key: keyof ExperimentFlags, enabled: boolean) => void;
  setCamera: (pos: [number, number, number], look: [number, number, number]) => void;
  update: (elapsed: number) => void;
  showIsolatedQC: (url: string | null) => Promise<void>;
  worldGroup: THREE.Group;
  puddleSurface: THREE.Mesh;
}

export async function buildSharedRDScene(
  scene: THREE.Scene,
  camera: THREE.PerspectiveCamera,
  envTexture: THREE.Texture | null,
  customPuddleMesh?: THREE.Mesh,
): Promise<LabSceneHandles> {
  const worldGroup = new THREE.Group();
  worldGroup.name = 'RD_World_30x30m';
  scene.add(worldGroup);

  const qcGroup = new THREE.Group();
  qcGroup.name = 'RD_QC_Isolated';
  qcGroup.visible = false;
  scene.add(qcGroup);

  const flags: ExperimentFlags = {
    hdri: true,
    lightmap: true,
    lightProbe: true,
    ao: true,
    contactShadows: true,
    volumetric: true,
    aerialFog: true,
    reflections: true,
    pbr: true,
    vegetation: true,
    postfx: true,
  };

  // 1. Atmospheric Aerial Perspective (inspired by Slow Roads & Takram Three Geospatial)
  const fogColor = new THREE.Color(0x9fb2cc);
  const aerialFog = new THREE.FogExp2(fogColor.getHex(), 0.0115);
  scene.fog = aerialFog;
  if (envTexture) {
    scene.environment = envTexture;
    scene.background = envTexture;
    scene.backgroundBlurriness = 0.08;
    scene.environmentIntensity = 0.72;
  } else {
    scene.background = fogColor;
  }

  // 2. Cinematic Late-Afternoon Golden-Hour Sun + Cool Sky Bounce + Spherical Harmonics LightProbe
  const sunLight = new THREE.DirectionalLight(0xffcf94, 3.6);
  sunLight.position.set(16, 14, 18);
  sunLight.castShadow = true;
  sunLight.shadow.mapSize.set(2048, 2048);
  sunLight.shadow.camera.near = 2;
  sunLight.shadow.camera.far = 65;
  sunLight.shadow.camera.left = -20;
  sunLight.shadow.camera.right = 20;
  sunLight.shadow.camera.top = 20;
  sunLight.shadow.camera.bottom = -20;
  sunLight.shadow.bias = -0.0004;
  sunLight.shadow.normalBias = 0.02;
  scene.add(sunLight);

  const hemiLight = new THREE.HemisphereLight(0x9ec0ea, 0x3b2d22, 0.75);
  scene.add(hemiLight);

  const sh = new THREE.SphericalHarmonics3();
  sh.coefficients[0].set(0.45, 0.42, 0.44);
  sh.coefficients[1].set(0.18, 0.14, 0.08);
  sh.coefficients[2].set(-0.08, -0.05, 0.12);
  const lightProbe = new THREE.LightProbe(sh, 0.75);
  scene.add(lightProbe);

  // Warm Lantern Point Light beside the medieval door
  const lanternLight = new THREE.PointLight(0xff9c42, 8.5, 11, 1.6);
  lanternLight.position.set(4.1, 2.45, -1.9);
  worldGroup.add(lanternLight);

  // 3. Loaders (with MeshoptDecoder enabled for Meshopt compression benchmark!)
  const loader = new GLTFLoader();
  loader.setMeshoptDecoder(MeshoptDecoder);
  const texLoader = new THREE.TextureLoader();

  const cyclesLightmap = texLoader.load('/assets/rd_lab/rd_building_lightmap.png');
  cyclesLightmap.flipY = false;
  cyclesLightmap.colorSpace = THREE.SRGBColorSpace;

  const [terrainGLB, buildingGLB, warriorGLB, alpineGLB, rockFaceGLB, mossRocksGLB, shrubGLB, bushGLB, barrelGLB] =
    await Promise.all([
      loader.loadAsync('/assets/rd_lab/rd_terrain_30m.glb'),
      loader.loadAsync('/assets/rd_lab/rd_medieval_building.glb'),
      loader.loadAsync('/assets/characters/guerreiro_ordem.glb'),
      loader.loadAsync('/assets/v5/10_terreno_montanhoso_v5.glb'),
      loader.loadAsync('/assets/v5_source/rock_face_01/rock_face_01_1k.gltf'),
      loader.loadAsync('/assets/hero_v4/ph_rocks/rock_moss_set_01_1k.gltf'),
      loader.loadAsync('/assets/v5_source/shrub_02/shrub_02_1k.gltf'),
      loader.loadAsync('/assets/v5_source/wild_rooibos_bush/wild_rooibos_bush_1k.gltf'),
      loader.loadAsync('/assets/environments/optimized/barrel_opt.glb'),
    ]);

  // Track PBR materials for A/B toggle (PBR normal/roughness ON vs flat diffuse OFF)
  const pbrBackup: { mat: THREE.MeshStandardMaterial; normalMap: THREE.Texture | null; roughnessMap: THREE.Texture | null }[] = [];
  const lightmapMats: THREE.MeshStandardMaterial[] = [];

  const registerPBR = (root: THREE.Object3D, applyCyclesLM = false) => {
    root.traverse((o) => {
      if (o instanceof THREE.Mesh) {
        o.castShadow = true;
        o.receiveShadow = true;
        const mats = Array.isArray(o.material) ? o.material : [o.material];
        for (const m of mats) {
          if (m instanceof THREE.MeshStandardMaterial) {
            pbrBackup.push({ mat: m, normalMap: m.normalMap, roughnessMap: m.roughnessMap });
            if (applyCyclesLM && o.geometry.attributes.uv1) {
              m.lightMap = cyclesLightmap;
              m.lightMapIntensity = 1.15;
              m.aoMap = cyclesLightmap;
              m.aoMapIntensity = 0.65;
              lightmapMats.push(m);
            }
          }
        }
      }
    });
  };

  // 4. 30m x 30m Sculpted Elevation Terrain + Distant Alpine DEM Horizon
  registerPBR(terrainGLB.scene, false);
  terrainGLB.scene.traverse((o) => {
    if (o instanceof THREE.Mesh) {
      o.castShadow = false;
      o.receiveShadow = true;
    }
  });
  worldGroup.add(terrainGLB.scene);

  alpineGLB.scene.position.set(0, -1.5, -28);
  alpineGLB.scene.traverse((o) => {
    if (o instanceof THREE.Mesh && o.material instanceof THREE.MeshStandardMaterial) {
      o.material.roughness = 0.92;
      o.material.emissive = new THREE.Color(0x4b6282);
      o.material.emissiveIntensity = 0.18;
      o.castShadow = false;
      o.receiveShadow = false;
    }
  });
  worldGroup.add(alpineGLB.scene);

  // 5. Original Hero Medieval Building with REAL Blender Cycles UV2 Lightmap!
  const bldg = buildingGLB.scene;
  bldg.position.set(3.4, 0.0, -5.2);
  bldg.rotation.y = -0.32;
  registerPBR(bldg, true);
  worldGroup.add(bldg);

  // 6. Cape-Free Realistic Medieval Warrior (clean Walk/Idle pose)
  const warrior = warriorGLB.scene;
  warrior.position.set(-1.4, 0.0, 2.6);
  warrior.rotation.y = Math.PI * 0.85;
  registerPBR(warrior, false);
  worldGroup.add(warrior);
  let warriorMixer: THREE.AnimationMixer | null = null;
  if (warriorGLB.animations.length > 0) {
    warriorMixer = new THREE.AnimationMixer(warrior);
    const idle = warriorGLB.animations.find((a) => a.name.toLowerCase().includes('idle')) ?? warriorGLB.animations[0];
    warriorMixer.clipAction(idle).play();
    warriorMixer.update(0.2);
  }

  // 7. Photogrammetry Rocks & Barrels anchoring the 30m x 30m perimeter
  const rockSpecs: [number, number, number, number, number][] = [
    [-9.5, -0.4, -9.2, 2.4, 0.4],
    [11.2, -0.4, -8.5, 2.2, 2.1],
    [-11.8, -0.3, 2.5, 1.9, 1.2],
  ];
  for (const [rx, ry, rz, rs, rrot] of rockSpecs) {
    const rk = rockFaceGLB.scene.clone(true);
    rk.position.set(rx, ry, rz);
    rk.scale.setScalar(rs);
    rk.rotation.y = rrot;
    registerPBR(rk, false);
    worldGroup.add(rk);
  }
  for (const [mx, mz, ms, mr] of [
    [-4.8, -4.5, 1.3, 0.6],
    [6.4, 1.8, 1.2, 2.2],
    [-5.5, 5.2, 1.1, 1.5],
  ]) {
    const mrk = mossRocksGLB.scene.clone(true);
    mrk.position.set(mx, 0.0, mz);
    mrk.scale.setScalar(ms);
    mrk.rotation.y = mr;
    registerPBR(mrk, false);
    worldGroup.add(mrk);
  }
  for (const [bx, bz] of [[0.6, -2.5], [1.45, -2.85]]) {
    const br = barrelGLB.scene.clone(true);
    br.position.set(bx, 0.0, bz);
    registerPBR(br, false);
    worldGroup.add(br);
  }

  // 8. Specialized Vegetation Group (@dgreenheck/ez-tree MIT Oak & Pine + Instanced Wind Grass + Poly Haven Shrubs!)
  const vegGroup = new THREE.Group();
  vegGroup.name = 'RD_SpecializedVegetation';
  worldGroup.add(vegGroup);

  const treeSpecs: { preset: string; pos: [number, number, number]; scale: number; seed: number }[] = [
    { preset: 'Oak Medium', pos: [-7.2, 0.0, -4.8], scale: 0.36, seed: 4201 },
    { preset: 'Pine Large', pos: [-4.5, 0.0, -11.5], scale: 0.38, seed: 5102 },
    { preset: 'Pine Medium', pos: [9.2, 0.0, -10.8], scale: 0.36, seed: 5103 },
    { preset: 'Pine Large', pos: [11.5, 0.0, -2.2], scale: 0.34, seed: 5104 },
    { preset: 'Ash Medium', pos: [-9.8, 0.0, 4.8], scale: 0.33, seed: 6201 },
  ];
  const ezTrees: Tree[] = [];
  for (const spec of treeSpecs) {
    const t = new Tree();
    t.loadPreset(spec.preset);
    t.options.seed = spec.seed;
    t.generate();
    t.position.set(spec.pos[0], spec.pos[1], spec.pos[2]);
    t.scale.setScalar(spec.scale);
    t.traverse((o) => {
      if (o instanceof THREE.Mesh) {
        o.castShadow = true;
        o.receiveShadow = true;
      }
    });
    vegGroup.add(t);
    ezTrees.push(t);
  }

  // Instanced Wind-Swept Grass Blade Field (inspired by The Lone Oak & Drusniel — 2,800 blades in 1 draw call!)
  const bladeGeo = new THREE.PlaneGeometry(0.08, 0.42, 1, 2);
  bladeGeo.translate(0, 0.21, 0);
  const posAttr = bladeGeo.attributes.position;
  for (let i = 0; i < posAttr.count; i++) {
    const y = posAttr.getY(i);
    const t = y / 0.42;
    posAttr.setX(i, posAttr.getX(i) * (1.0 - t * 0.85));
    posAttr.setZ(i, t * t * 0.09);
  }
  bladeGeo.computeVertexNormals();
  const grassMat = new THREE.MeshStandardMaterial({
    color: 0x4b6a32,
    roughness: 0.78,
    metalness: 0.0,
    side: THREE.DoubleSide,
  });
  const grassCount = 2600;
  const grassInst = new THREE.InstancedMesh(bladeGeo, grassMat, grassCount);
  grassInst.receiveShadow = true;
  const dummy = new THREE.Object3D();
  const col = new THREE.Color();
  let placed = 0;
  let rng = 1337;
  const nextRand = () => {
    rng = (rng * 16807) % 2147483647;
    return (rng - 1) / 2147483646;
  };
  while (placed < grassCount) {
    const gx = (nextRand() - 0.5) * 28.0;
    const gz = (nextRand() - 0.5) * 28.0;
    // Leave central cobblestone court & building footprint clear!
    const inCourt = Math.hypot(gx - 0.2, gz - 1.5) < 4.8;
    const inBuilding = gx > -0.8 && gx < 7.6 && gz > -9.2 && gz < -1.4;
    if (inCourt || inBuilding) continue;
    dummy.position.set(gx, 0.0, gz);
    dummy.rotation.set((nextRand() - 0.5) * 0.22, nextRand() * Math.PI * 2, (nextRand() - 0.5) * 0.22);
    const sc = 0.65 + nextRand() * 0.85;
    dummy.scale.set(sc, sc, sc);
    dummy.updateMatrix();
    grassInst.setMatrixAt(placed, dummy.matrix);
    col.setHSL(0.24 + (nextRand() - 0.5) * 0.06, 0.36 + nextRand() * 0.14, 0.22 + nextRand() * 0.14);
    grassInst.setColorAt(placed, col);
    placed++;
  }
  grassInst.instanceMatrix.needsUpdate = true;
  if (grassInst.instanceColor) grassInst.instanceColor.needsUpdate = true;
  vegGroup.add(grassInst);

  // Poly Haven Shrubs & Bushes framing the building and rocks
  for (const [sx, sz, ss, srot] of [
    [-4.6, -2.8, 1.5, 0.4], [-6.2, 2.2, 1.7, 1.8], [7.2, -1.6, 1.6, 2.5], [5.8, 4.4, 1.5, 0.9],
  ]) {
    const shObj = shrubGLB.scene.clone(true);
    shObj.position.set(sx, 0, sz);
    shObj.scale.setScalar(ss);
    shObj.rotation.y = srot;
    vegGroup.add(shObj);

    const buObj = bushGLB.scene.clone(true);
    buObj.position.set(sx + 1.1, 0, sz - 0.8);
    buObj.scale.setScalar(ss * 0.9);
    buObj.rotation.y = srot + 1.1;
    vegGroup.add(buObj);
  }

  // 9. Small Reflective Rainwater Puddle with Damp Stone Halo
  const puddleGroup = new THREE.Group();
  puddleGroup.name = 'RD_PuddleReflections';
  worldGroup.add(puddleGroup);

  const dampTex = (() => {
    const c = document.createElement('canvas');
    c.width = 256; c.height = 256;
    const ctx = c.getContext('2d')!;
    const g = ctx.createRadialGradient(128, 128, 28, 128, 128, 122);
    g.addColorStop(0, 'rgba(255,255,255,1)');
    g.addColorStop(0.65, 'rgba(255,255,255,0.65)');
    g.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, 256, 256);
    return new THREE.CanvasTexture(c);
  })();

  const dampHalo = new THREE.Mesh(
    new THREE.PlaneGeometry(4.2, 5.6),
    new THREE.MeshStandardMaterial({
      color: 0x261f18, roughness: 0.22, metalness: 0.08,
      alphaMap: dampTex, transparent: true, opacity: 0.62, depthWrite: false,
    }),
  );
  dampHalo.rotation.x = -Math.PI / 2;
  dampHalo.position.set(2.2, 0.015, 3.2);
  puddleGroup.add(dampHalo);

  const puddleSurface = customPuddleMesh ?? new THREE.Mesh(
    new THREE.CircleGeometry(1.65, 48),
    new THREE.MeshStandardMaterial({
      color: 0x8ea3b8,
      roughness: 0.06,
      metalness: 0.88,
      envMapIntensity: 1.65,
      transparent: true,
      opacity: 0.82,
    }),
  );
  puddleSurface.rotation.x = -Math.PI / 2;
  puddleSurface.scale.set(1.0, 1.38, 1.0);
  puddleSurface.position.set(2.2, 0.025, 3.2);
  puddleGroup.add(puddleSurface);

  // 10. Ground Contact Shadows Group (soft radial AO decals beneath character, barrels & rocks)
  const contactGroup = new THREE.Group();
  contactGroup.name = 'RD_ContactShadows';
  worldGroup.add(contactGroup);
  const csMat = new THREE.MeshBasicMaterial({
    map: dampTex, color: 0x090807, transparent: true, opacity: 0.58, depthWrite: false,
  });
  for (const [cx, cz, cr] of [
    [-1.4, 2.6, 1.35], [0.6, -2.5, 1.15], [1.45, -2.85, 1.15], [-4.8, -4.5, 2.2],
  ]) {
    const d = new THREE.Mesh(new THREE.PlaneGeometry(cr, cr), csMat);
    d.rotation.x = -Math.PI / 2;
    d.position.set(cx, 0.018, cz);
    contactGroup.add(d);
  }

  // 11. Volumetric Golden-Hour Sunbeams (God Rays)
  const volGroup = new THREE.Group();
  volGroup.name = 'RD_VolumetricGodRays';
  worldGroup.add(volGroup);
  const rayMat = new THREE.MeshBasicMaterial({
    color: 0xffd599,
    transparent: true,
    opacity: 0.055,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
    side: THREE.DoubleSide,
  });
  for (const [rx, ry, rz, rr] of [[-2.0, 6.2, -3.5, 1.8], [1.5, 6.8, -1.0, 2.2], [6.0, 6.5, -5.0, 2.0]]) {
    const cone = new THREE.Mesh(new THREE.ConeGeometry(rr, 15, 20, 1, true), rayMat);
    cone.position.set(rx, ry, rz);
    cone.rotation.set(0.45, 0, -0.52);
    volGroup.add(cone);
  }

  // Default Hero Camera
  camera.position.set(-4.2, 2.35, 9.8);
  camera.lookAt(1.2, 2.1, -4.2);

  const setExperiment = (key: keyof ExperimentFlags, enabled: boolean) => {
    flags[key] = enabled;
    if (key === 'hdri') {
      scene.environment = enabled ? envTexture : null;
      scene.environmentIntensity = enabled ? 0.72 : 0.0;
    } else if (key === 'lightmap') {
      for (const m of lightmapMats) {
        m.lightMap = enabled ? cyclesLightmap : null;
        m.lightMapIntensity = enabled ? 1.15 : 0.0;
        m.needsUpdate = true;
      }
    } else if (key === 'lightProbe') {
      lightProbe.visible = enabled;
      lightProbe.intensity = enabled ? 0.75 : 0.0;
    } else if (key === 'ao') {
      for (const m of lightmapMats) {
        m.aoMap = enabled ? cyclesLightmap : null;
        m.aoMapIntensity = enabled ? 0.65 : 0.0;
        m.needsUpdate = true;
      }
    } else if (key === 'contactShadows') {
      contactGroup.visible = enabled;
    } else if (key === 'volumetric') {
      volGroup.visible = enabled;
    } else if (key === 'aerialFog') {
      scene.fog = enabled ? aerialFog : null;
    } else if (key === 'reflections') {
      puddleGroup.visible = enabled;
    } else if (key === 'pbr') {
      for (const entry of pbrBackup) {
        entry.mat.normalMap = enabled ? entry.normalMap : null;
        entry.mat.roughnessMap = enabled ? entry.roughnessMap : null;
        entry.mat.needsUpdate = true;
      }
    } else if (key === 'vegetation') {
      vegGroup.visible = enabled;
    }
  };

  const setCamera = (pos: [number, number, number], look: [number, number, number]) => {
    camera.position.set(pos[0], pos[1], pos[2]);
    camera.lookAt(look[0], look[1], look[2]);
    camera.updateMatrixWorld();
  };

  const showIsolatedQC = async (url: string | null) => {
    while (qcGroup.children.length > 0) qcGroup.remove(qcGroup.children[0]);
    if (!url) {
      qcGroup.visible = false;
      worldGroup.visible = true;
      scene.fog = flags.aerialFog ? aerialFog : null;
      return;
    }
    worldGroup.visible = false;
    qcGroup.visible = true;
    scene.fog = null;
    const gltf = await loader.loadAsync(url);
    const obj = gltf.scene;
    qcGroup.add(obj);
    if (gltf.animations.length > 0) {
      const mx = new THREE.AnimationMixer(obj);
      const idle = gltf.animations.find((a) => a.name.toLowerCase().includes('idle')) ?? gltf.animations[0];
      mx.clipAction(idle).play();
      mx.update(0.2);
    }
    const box = new THREE.Box3().setFromObject(obj);
    const center = box.getCenter(new THREE.Vector3());
    const rad = Math.max(0.3, box.getSize(new THREE.Vector3()).length() * 0.5);
    const dist = rad * 2.55;
    camera.position.set(center.x + dist * 0.48, center.y + dist * 0.28, center.z + dist * 0.88);
    camera.lookAt(center);
    camera.updateMatrixWorld();
  };

  const update = (elapsed: number) => {
    if (warriorMixer) warriorMixer.update(0.016);
    for (const t of ezTrees) {
      t.update(elapsed);
    }
    lanternLight.intensity = 8.2 + Math.sin(elapsed * 6.5) * 0.8;
  };

  return {
    scene,
    camera,
    sunLight,
    hemiLight,
    lightProbe,
    envTexture,
    flags,
    setExperiment,
    setCamera,
    update,
    showIsolatedQC,
    worldGroup,
    puddleSurface,
  };
}
