import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { SplatMesh, SparkRenderer } from '@sparkjsdev/spark';
import RAPIER from '@dimforge/rapier3d-compat';

const canvas = document.getElementById('canvas') as HTMLCanvasElement;
const statsEl = document.getElementById('stats') as HTMLDivElement;

const tStart = performance.now();

const renderer = new THREE.WebGLRenderer({
  canvas,
  antialias: true,
  preserveDrawingBuffer: true,
});
renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.05;
renderer.outputColorSpace = THREE.SRGBColorSpace;

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x0c0a08);

const camera = new THREE.PerspectiveCamera(54, window.innerWidth / window.innerHeight, 0.1, 120);
camera.position.set(2.4, 2.05, 4.1);

const controls = new OrbitControls(camera, canvas);
controls.target.set(-0.3, 1.35, -1.6);
controls.enableDamping = true;
controls.update();

// Dynamic lighting for traditional 3D character & physics props inside the 3DGS Tavern
const hemi = new THREE.HemisphereLight(0xffd7a3, 0x2e1f15, 0.72);
scene.add(hemi);

const hearthLight = new THREE.PointLight(0xff7d30, 18, 12, 1.5);
hearthLight.position.set(-4.8, 1.05, 0.4);
hearthLight.castShadow = true;
hearthLight.shadow.mapSize.set(1024, 1024);
scene.add(hearthLight);

const chandelierLight = new THREE.PointLight(0xffc982, 14, 14, 1.4);
chandelierLight.position.set(0.0, 3.4, -0.2);
chandelierLight.castShadow = true;
chandelierLight.shadow.mapSize.set(1024, 1024);
scene.add(chandelierLight);

// Hybrid Shadow-Catcher floor (allows 3D character & crates to cast contact shadows onto the 3DGS floor!)
const shadowFloor = new THREE.Mesh(
  new THREE.PlaneGeometry(12, 11),
  new THREE.ShadowMaterial({ opacity: 0.48 }),
);
shadowFloor.rotation.x = -Math.PI / 2;
shadowFloor.position.y = 0.01;
shadowFloor.receiveShadow = true;
scene.add(shadowFloor);

// State exposed for automated Playwright 1080p capture & video recording
interface DynamicBody {
  mesh: THREE.Mesh;
  body: RAPIER.RigidBody;
}

const state = {
  ready: false,
  loadMs: 0,
  splatCount: 0,
  colliderCount: 0,
  showColliders: false,
  renderer,
  scene,
  camera,
  controls,
  colliderWireframeGroup: new THREE.Group(),
  warriorRoot: null as THREE.Object3D | null,
  warriorMixer: null as THREE.AnimationMixer | null,
  dynamicBodies: [] as DynamicBody[],
  world: null as RAPIER.World | null,
  spawnProp: () => {},
  setCameraPreset: (_idx: number) => {},
  toggleColliders: (_force?: boolean) => {},
};
scene.add(state.colliderWireframeGroup);
state.colliderWireframeGroup.visible = false;

async function init() {
  // 1. Initialize Rapier Physics
  await RAPIER.init();
  const world = new RAPIER.World({ x: 0.0, y: -9.81, z: 0.0 });
  state.world = world;

  // 2. Load 3DGS Medieval Tavern via @sparkjsdev/spark (SparkRenderer + SplatMesh)
  const sparkRenderer = new SparkRenderer({ renderer });
  scene.add(sparkRenderer);
  const splat = new SplatMesh({ url: '/assets/rd_cde/lab_c_tavern.ply' });
  scene.add(splat);
  await splat.initialized;
  // Warm up Spark Web Worker sort on 3 initial frames
  for (let i = 0; i < 3; i++) {
    renderer.render(scene, camera);
    await new Promise((r) => setTimeout(r, 120));
  }
  state.splatCount = splat.packedSplats?.numSplats ?? 120000;

  // 3. Load Independent Rapier Collision Mesh (GLB) + Wireframe Debug Overlay
  const gltfLoader = new GLTFLoader();
  const [collidersGltf, warriorGltf, crateGltf] = await Promise.all([
    gltfLoader.loadAsync('/assets/rd_cde/lab_c_tavern_colliders.glb'),
    gltfLoader.loadAsync('/assets/characters/guerreiro_ordem.glb'),
    gltfLoader.loadAsync('/assets/environments/optimized/crate_opt.glb'),
  ]);

  const wireMat = new THREE.MeshBasicMaterial({
    color: 0x06b2b2,
    wireframe: true,
    transparent: true,
    opacity: 0.65,
  });

  collidersGltf.scene.updateMatrixWorld(true);
  collidersGltf.scene.traverse((obj) => {
    if (!(obj instanceof THREE.Mesh)) return;
    const geom = obj.geometry.clone();
    geom.applyMatrix4(obj.matrixWorld);
    const posAttr = geom.getAttribute('position');
    if (!posAttr) return;
    const vertices = new Float32Array(posAttr.array);
    let indices: Uint32Array;
    if (geom.index) {
      indices = new Uint32Array(geom.index.array);
    } else {
      indices = new Uint32Array(posAttr.count);
      for (let i = 0; i < posAttr.count; i++) indices[i] = i;
    }
    const desc = RAPIER.ColliderDesc.trimesh(vertices, indices);
    world.createCollider(desc);
    state.colliderCount += 1;

    const wireMesh = new THREE.Mesh(geom, wireMat);
    state.colliderWireframeGroup.add(wireMesh);
  });

  // 4. Add Articulated 3D Protagonist inside the Gaussian Splat Tavern (tests depth occlusion & dynamic lighting!)
  const warrior = warriorGltf.scene;
  warrior.position.set(0.35, 0.0, 0.35);
  warrior.rotation.y = Math.PI * 0.85;
  warrior.traverse((o) => {
    if (o instanceof THREE.Mesh) {
      o.castShadow = true;
      o.receiveShadow = true;
    }
  });
  scene.add(warrior);
  state.warriorRoot = warrior;

  if (warriorGltf.animations.length > 0) {
    const mixer = new THREE.AnimationMixer(warrior);
    const idle = warriorGltf.animations.find((a) => a.name.toLowerCase().includes('idle')) ?? warriorGltf.animations[0];
    mixer.clipAction(idle).play();
    mixer.update(0.1);
    state.warriorMixer = mixer;
  }

  // Extract crate geometry/material for Rapier rigidbody physics demonstration
  let crateGeo: THREE.BufferGeometry = new THREE.BoxGeometry(0.45, 0.45, 0.45);
  let crateMat: THREE.Material = new THREE.MeshStandardMaterial({ color: 0x7a5634, roughness: 0.85 });
  crateGltf.scene.traverse((o) => {
    if (o instanceof THREE.Mesh) {
      crateGeo = o.geometry.clone();
      crateGeo.scale(0.55, 0.55, 0.55);
      crateMat = o.material;
    }
  });

  const spawnProp = (px?: number, py?: number, pz?: number) => {
    const x = px ?? (Math.random() - 0.5) * 3.0;
    const y = py ?? 2.6;
    const z = pz ?? (-1.6 + (Math.random() - 0.5) * 1.4);
    const rb = world.createRigidBody(RAPIER.RigidBodyDesc.dynamic().setTranslation(x, y, z));
    world.createCollider(RAPIER.ColliderDesc.cuboid(0.22, 0.22, 0.22).setRestitution(0.35), rb);
    const mesh = new THREE.Mesh(crateGeo, crateMat);
    mesh.castShadow = true;
    mesh.receiveShadow = true;
    mesh.position.set(x, y, z);
    scene.add(mesh);
    state.dynamicBodies.push({ mesh, body: rb });
  };
  state.spawnProp = spawnProp;

  // Spawn 3 initial physical crates resting/falling onto the bar counter and floor
  spawnProp(-0.9, 1.85, 2.0);
  spawnProp(1.3, 1.75, 2.0);
  spawnProp(-1.7, 1.65, -0.5);

  // Step physics briefly so initial crates settle cleanly on Rapier colliders
  for (let i = 0; i < 65; i++) world.step();
  for (const item of state.dynamicBodies) {
    const t = item.body.translation();
    const r = item.body.rotation();
    item.mesh.position.set(t.x, t.y, t.z);
    item.mesh.quaternion.set(r.x, r.y, r.z, r.w);
  }

  const presets = [
    { pos: [2.4, 2.05, 4.1], look: [-0.3, 1.35, -1.6] },   // Main Tavern + Bar + Warrior + Hearth
    { pos: [-2.6, 1.95, 3.8], look: [0.4, 1.35, -2.0] },   // Opposite angle showing depth occlusion
    { pos: [0.35, 1.65, 2.55], look: [0.35, 1.25, 0.2] },  // Close-up of 3D Warrior lit inside 3DGS
  ];
  let camIdx = 0;
  state.setCameraPreset = (idx: number) => {
    camIdx = idx % presets.length;
    const p = presets[camIdx];
    camera.position.set(p.pos[0], p.pos[1], p.pos[2]);
    controls.target.set(p.look[0], p.look[1], p.look[2]);
    controls.update();
  };

  state.toggleColliders = (force?: boolean) => {
    state.showColliders = typeof force === 'boolean' ? force : !state.showColliders;
    state.colliderWireframeGroup.visible = state.showColliders;
  };

  document.getElementById('btn-collider')?.addEventListener('click', () => state.toggleColliders());
  document.getElementById('btn-spawn')?.addEventListener('click', () => spawnProp());
  document.getElementById('btn-cam')?.addEventListener('click', () => state.setCameraPreset(camIdx + 1));

  window.addEventListener('keydown', (e) => {
    if (e.code === 'Space') state.toggleColliders();
    if (e.code === 'KeyF') spawnProp();
    if (e.code === 'KeyC') state.setCameraPreset(camIdx + 1);
  });

  state.loadMs = Math.round(performance.now() - tStart);
  state.ready = true;
  (window as unknown as Record<string, unknown>).__LAB_C__ = state;
  updateHud(60, 16.6);
}

function updateHud(fps: number, frameMs: number) {
  const mem = (performance as unknown as { memory?: { usedJSHeapSize: number } }).memory;
  const heapMb = mem ? `${(mem.usedJSHeapSize / (1024 * 1024)).toFixed(1)} MB` : 'N/D';
  statsEl.innerHTML = [
    `Backend: WebGL 2 (Spark 0.1.10 — WebGPU: INCOMPATÍVEL nesta versão)`,
    `Splats 3DGS: ${state.splatCount.toLocaleString()} | Colisores Rapier: ${state.colliderCount}`,
    `Load: ${state.loadMs} ms | FPS: ${Math.round(fps)} (${frameMs.toFixed(1)} ms)`,
    `Draw Calls: ${renderer.info.render.calls} | Heap JS: ${heapMb}`,
  ].join('<br>');
}

const clock = new THREE.Clock();
let elapsed = 0;
let hudTimer = 0;

function animate() {
  requestAnimationFrame(animate);
  if ((window as unknown as Record<string, unknown>).__CAPTURE_PAUSE__) return;
  const dt = Math.min(clock.getDelta(), 0.05);
  elapsed += dt;

  if (state.world) {
    state.world.step();
    for (const item of state.dynamicBodies) {
      const t = item.body.translation();
      const r = item.body.rotation();
      item.mesh.position.set(t.x, t.y, t.z);
      item.mesh.quaternion.set(r.x, r.y, r.z, r.w);
    }
  }
  if (state.warriorMixer) state.warriorMixer.update(dt);
  hearthLight.intensity = 18 + Math.sin(elapsed * 7.2) * 2.4;
  controls.update();

  const t0 = performance.now();
  renderer.render(scene, camera);
  const fms = Math.max(0.1, performance.now() - t0);
  hudTimer += dt;
  if (hudTimer > 0.35) {
    hudTimer = 0;
    updateHud(dt > 0 ? 1 / dt : 60, fms);
  }
}

window.addEventListener('resize', () => {
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
});

init().then(() => animate());
