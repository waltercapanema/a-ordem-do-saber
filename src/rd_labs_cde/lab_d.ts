import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { RGBELoader } from 'three/examples/jsm/loaders/RGBELoader.js';
import { Tree } from '@dgreenheck/ez-tree';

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
renderer.toneMappingExposure = 1.02;
renderer.outputColorSpace = THREE.SRGBColorSpace;

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x52627a);
scene.fog = new THREE.FogExp2(0x9ab0cc, 0.0055);

const camera = new THREE.PerspectiveCamera(50, window.innerWidth / window.innerHeight, 0.15, 220);
camera.position.set(0.3, 2.25, 8.6);

const controls = new OrbitControls(camera, canvas);
controls.target.set(0.2, 2.2, -5.0);
controls.enableDamping = true;
controls.update();

// Dynamic Golden Hour sun (primarily for dynamic character shadows & specular accents; GI comes from Cycles Lightmap!)
const hemi = new THREE.HemisphereLight(0x9ec0ec, 0x3b3026, 0.45);
scene.add(hemi);

const sun = new THREE.DirectionalLight(0xffb566, 2.8);
sun.position.set(-28, 16, 18);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
sun.shadow.camera.left = -20;
sun.shadow.camera.right = 20;
sun.shadow.camera.top = 20;
sun.shadow.camera.bottom = -20;
sun.shadow.bias = -0.0004;
sun.shadow.normalBias = 0.025;
scene.add(sun);

const sh = new THREE.SphericalHarmonics3();
sh.coefficients[0].set(0.46, 0.40, 0.36);
sh.coefficients[1].set(0.06, 0.12, 0.20);
sh.coefficients[2].set(0.24, 0.14, 0.06);
scene.add(new THREE.LightProbe(sh, 0.65));

type LightmapMode = 'on' | 'off' | 'debug';

const staticMats: { mesh: THREE.Mesh; origMat: THREE.MeshStandardMaterial }[] = [];
let cyclesLightmap: THREE.Texture | null = null;
let debugLmMat: THREE.MeshBasicMaterial | null = null;

const state = {
  ready: false,
  loadMs: 0,
  mode: 'on' as LightmapMode,
  renderer,
  scene,
  camera,
  controls,
  ezTrees: [] as Tree[],
  setLightmapMode: (_mode: LightmapMode) => {},
};

async function init() {
  // 1. Load Golden Hour HDRI
  const pmrem = new THREE.PMREMGenerator(renderer);
  await new Promise<void>((resolve) => {
    new RGBELoader().load(
      '/assets/textures/belfast_sunset_puresky_1k.hdr',
      (hdr) => {
        const envRT = pmrem.fromEquirectangular(hdr);
        scene.environment = envRT.texture;
        scene.background = envRT.texture;
        scene.backgroundBlurriness = 0.02;
        scene.environmentIntensity = 0.58;
        hdr.dispose();
        pmrem.dispose();
        resolve();
      },
      undefined,
      () => {
        pmrem.dispose();
        resolve();
      },
    );
  });

  // 2. Load Blender Cycles Denoised Lightmap + Courtyard GLB + Warrior + Mountains
  const texLoader = new THREE.TextureLoader();
  const gltfLoader = new GLTFLoader();

  const [lmTex, courtyardGltf, warriorGltf, mountainGltf] = await Promise.all([
    texLoader.loadAsync('/assets/rd_cde/lab_d_cycles_lightmap.png'),
    gltfLoader.loadAsync('/assets/rd_cde/lab_d_courtyard.glb'),
    gltfLoader.loadAsync('/assets/characters/guerreiro_ordem.glb'),
    gltfLoader.loadAsync('/assets/v5/10_terreno_montanhoso_v5.glb'),
  ]);

  lmTex.flipY = false;
  lmTex.colorSpace = THREE.SRGBColorSpace;
  lmTex.channel = 1; // UV2 ("LightmapUV")!
  cyclesLightmap = lmTex;

  debugLmMat = new THREE.MeshBasicMaterial({ map: lmTex });

  // Load 2K Poly Haven cobblestone PBR textures for the ground mesh
  const [cobbleDiff, cobbleNor, cobbleRough] = await Promise.all([
    texLoader.loadAsync('/assets/textures/cobblestone_diff.jpg'),
    texLoader.loadAsync('/assets/textures/cobblestone_nor.jpg'),
    texLoader.loadAsync('/assets/textures/cobblestone_rough.jpg'),
  ]);
  for (const t of [cobbleDiff, cobbleNor, cobbleRough]) {
    t.wrapS = THREE.RepeatWrapping;
    t.wrapT = THREE.RepeatWrapping;
    t.repeat.set(0.68, 0.68);
  }
  cobbleDiff.colorSpace = THREE.SRGBColorSpace;
  const cobblePbrMat = new THREE.MeshStandardMaterial({
    map: cobbleDiff,
    normalMap: cobbleNor,
    normalScale: new THREE.Vector2(2.1, 2.1),
    roughnessMap: cobbleRough,
    roughness: 0.90,
    color: 0x8e8478,
    lightMap: lmTex,
    lightMapIntensity: 1.15,
  });

  // Attach Cycles Lightmap to every static courtyard material on UV channel 1
  courtyardGltf.scene.traverse((o) => {
    if (o instanceof THREE.Mesh && o.material instanceof THREE.MeshStandardMaterial) {
      o.castShadow = true;
      o.receiveShadow = true;
      if (o.name.toLowerCase().includes('cobble')) {
        o.material = cobblePbrMat;
        staticMats.push({ mesh: o, origMat: cobblePbrMat });
        return;
      }
      const mat = o.material;
      if (o.geometry.getAttribute('uv1')) {
        mat.lightMap = lmTex;
        mat.lightMapIntensity = 1.15;
        mat.needsUpdate = true;
      }
      staticMats.push({ mesh: o, origMat: mat });
    }
  });
  scene.add(courtyardGltf.scene);

  // Add DEM alpine mountains in background
  mountainGltf.scene.position.set(0, -1.5, 14);
  scene.add(mountainGltf.scene);

  // Add 4 naturalistic @dgreenheck/ez-tree conifers framing the gatehouse
  const treeSpecs: [number, number, number, number][] = [
    [-11.5, -13.5, 0.42, 101],
    [11.5, -13.5, 0.44, 102],
    [-14.5, -6.5, 0.36, 201],
    [14.2, -6.0, 0.38, 202],
  ];
  for (const [tx, tz, sc, seed] of treeSpecs) {
    const t = new Tree();
    t.loadPreset(seed >= 200 ? 'Oak Medium' : 'Pine Medium');
    t.options.seed = seed;
    if (t.options.leaves && typeof t.options.leaves.count === 'number') {
      t.options.leaves.count = Math.max(8, Math.round(t.options.leaves.count * 0.6));
    }
    t.generate();
    t.position.set(tx, 0, tz);
    t.scale.setScalar(sc);
    t.traverse((o) => {
      if (o instanceof THREE.Mesh) {
        o.castShadow = true;
        o.receiveShadow = true;
      }
    });
    state.ezTrees.push(t);
    scene.add(t);
  }

  // Add dynamic 3D Protagonist (NOT lightmapped — receives dynamic sun + LightProbe GI!)
  const warrior = warriorGltf.scene;
  warrior.position.set(0.0, 0.02, 3.6);
  warrior.rotation.y = Math.PI;
  warrior.traverse((o) => {
    if (o instanceof THREE.Mesh) {
      o.castShadow = true;
      o.receiveShadow = true;
    }
  });
  scene.add(warrior);

  state.setLightmapMode = (mode: LightmapMode) => {
    state.mode = mode;
    for (const { mesh, origMat } of staticMats) {
      if (mode === 'debug' && debugLmMat) {
        mesh.material = debugLmMat;
      } else {
        mesh.material = origMat;
        origMat.lightMap = mode === 'on' ? cyclesLightmap : null;
        origMat.lightMapIntensity = mode === 'on' ? 1.25 : 0;
        origMat.needsUpdate = true;
      }
    }
    updateHud(60, 16.6);
  };

  document.getElementById('btn-lm-on')?.addEventListener('click', () => state.setLightmapMode('on'));
  document.getElementById('btn-lm-off')?.addEventListener('click', () => state.setLightmapMode('off'));
  document.getElementById('btn-lm-debug')?.addEventListener('click', () => state.setLightmapMode('debug'));

  state.loadMs = Math.round(performance.now() - tStart);
  state.ready = true;
  (window as unknown as Record<string, unknown>).__LAB_D__ = state;
  updateHud(60, 16.6);
}

function updateHud(fps: number, frameMs: number) {
  const mem = (performance as unknown as { memory?: { usedJSHeapSize: number } }).memory;
  const heapMb = mem ? `${(mem.usedJSHeapSize / (1024 * 1024)).toFixed(1)} MB` : 'N/D';
  statsEl.innerHTML = [
    `Pipeline: Blender Cycles UV2 Lightmap (1024px Denoised) | Modo: <b>${state.mode.toUpperCase()}</b>`,
    `Malhas Lightmapped: ${staticMats.length} | Load: ${state.loadMs} ms`,
    `FPS: ${Math.round(fps)} (${frameMs.toFixed(1)} ms) | Draw Calls: ${renderer.info.render.calls}`,
    `Triângulos: ${renderer.info.render.triangles.toLocaleString()} | Heap JS: ${heapMb}`,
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
  for (const t of state.ezTrees) t.update(elapsed);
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
