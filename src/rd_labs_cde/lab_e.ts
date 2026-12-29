import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { RGBELoader } from 'three/examples/jsm/loaders/RGBELoader.js';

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
renderer.toneMappingExposure = 1.06;
renderer.outputColorSpace = THREE.SRGBColorSpace;

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x46556b);
scene.fog = new THREE.FogExp2(0x8ea2be, 0.008);

const camera = new THREE.PerspectiveCamera(44, window.innerWidth / window.innerHeight, 0.1, 150);
camera.position.set(0.0, 1.55, 4.7);

const controls = new OrbitControls(camera, canvas);
controls.target.set(0.0, 1.05, 0.0);
controls.enableDamping = true;
controls.update();

// Golden Hour Three-Point Cinematic Character Lighting
const hemi = new THREE.HemisphereLight(0x9ec0ec, 0x3b2f24, 0.78);
scene.add(hemi);

const sun = new THREE.DirectionalLight(0xffbe73, 3.4);
sun.position.set(-7, 9, 8);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
sun.shadow.camera.left = -6;
sun.shadow.camera.right = 6;
sun.shadow.camera.top = 6;
sun.shadow.camera.bottom = -6;
sun.shadow.bias = -0.0003;
sun.shadow.normalBias = 0.02;
scene.add(sun);

const rim = new THREE.DirectionalLight(0x8db6eb, 1.15);
rim.position.set(6, 5, -7);
scene.add(rim);

interface CharEntry {
  name: string;
  root: THREE.Object3D;
  mixer: THREE.AnimationMixer | null;
  clips: THREE.AnimationClip[];
  activeIdx: number;
}

const state = {
  ready: false,
  loadMs: 0,
  renderer,
  scene,
  camera,
  controls,
  chars: [] as CharEntry[],
  setPreset: (_preset: 'front' | 'back' | 'warrior' | 'innkeeper' | 'sentinel') => {},
  cycleAnimations: () => {},
};

async function init() {
  const pmrem = new THREE.PMREMGenerator(renderer);
  await new Promise<void>((resolve) => {
    new RGBELoader().load(
      '/assets/textures/belfast_sunset_puresky_1k.hdr',
      (hdr) => {
        const envRT = pmrem.fromEquirectangular(hdr);
        scene.environment = envRT.texture;
        scene.background = envRT.texture;
        scene.backgroundBlurriness = 0.06;
        scene.environmentIntensity = 0.72;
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

  const gltfLoader = new GLTFLoader();
  const texLoader = new THREE.TextureLoader();
  const [cobbleGltf, warriorGltf, innkeeperGltf, sentinelGltf, cobbleDiff, cobbleNor, cobbleRough] = await Promise.all([
    gltfLoader.loadAsync('/assets/hero_v4/cobble_street_3d.glb'),
    gltfLoader.loadAsync('/assets/rd_cde/lab_e_warrior.glb'),
    gltfLoader.loadAsync('/assets/rd_cde/lab_e_innkeeper.glb'),
    gltfLoader.loadAsync('/assets/rd_cde/lab_e_sentinel.glb'),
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
  const stageMat = new THREE.MeshStandardMaterial({
    map: cobbleDiff,
    normalMap: cobbleNor,
    normalScale: new THREE.Vector2(1.9, 1.9),
    roughnessMap: cobbleRough,
    roughness: 0.90,
    color: 0x8a8074,
  });

  // Ground stage using real 3D cobblestone surface with 2K Poly Haven PBR
  cobbleGltf.scene.position.set(0, -0.02, 0);
  cobbleGltf.scene.traverse((o) => {
    if (o instanceof THREE.Mesh) {
      o.material = stageMat;
      o.receiveShadow = true;
    }
  });
  scene.add(cobbleGltf.scene);

  // Soft contact shadows under all 3 characters
  const cCanv = document.createElement('canvas');
  cCanv.width = 64;
  cCanv.height = 64;
  const ctx = cCanv.getContext('2d')!;
  const grad = ctx.createRadialGradient(32, 32, 4, 32, 32, 30);
  grad.addColorStop(0, 'rgba(8,8,12,0.65)');
  grad.addColorStop(0.6, 'rgba(8,8,12,0.22)');
  grad.addColorStop(1, 'rgba(8,8,12,0)');
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, 64, 64);
  const shadowMat = new THREE.MeshBasicMaterial({
    map: new THREE.CanvasTexture(cCanv),
    transparent: true,
    depthWrite: false,
  });

  const lineup = [
    { name: 'Guerreiro da Ordem (sem capa)', gltf: warriorGltf, x: -1.45, rotY: 0.14 },
    { name: 'Mestre Aldric (Taverneiro)', gltf: innkeeperGltf, x: 0.0, rotY: 0.0 },
    { name: 'Sentinela da Ordem', gltf: sentinelGltf, x: 1.45, rotY: -0.14 },
  ];

  for (const item of lineup) {
    const root = item.gltf.scene;
    root.position.set(item.x, 0.0, 0.0);
    root.rotation.y = item.rotY;
    root.traverse((o) => {
      if (o instanceof THREE.Mesh) {
        o.castShadow = true;
        o.receiveShadow = true;
      }
    });
    scene.add(root);

    const cs = new THREE.Mesh(new THREE.PlaneGeometry(1.15, 1.15), shadowMat);
    cs.rotation.x = -Math.PI / 2;
    cs.position.set(item.x, 0.015, 0.0);
    scene.add(cs);

    let mixer: THREE.AnimationMixer | null = null;
    if (item.gltf.animations.length > 0) {
      mixer = new THREE.AnimationMixer(root);
      const idle = item.gltf.animations.find((a) => a.name.toLowerCase().includes('idle')) ?? item.gltf.animations[0];
      mixer.clipAction(idle).play();
      mixer.update(0.15);
    }
    state.chars.push({
      name: item.name,
      root,
      mixer,
      clips: item.gltf.animations,
      activeIdx: 0,
    });
  }

  state.setPreset = (preset) => {
    if (preset === 'front') {
      camera.position.set(0.0, 1.45, 4.4);
      controls.target.set(0.0, 0.98, 0.0);
    } else if (preset === 'back') {
      camera.position.set(0.0, 1.48, -4.4);
      controls.target.set(0.0, 0.98, 0.0);
    } else if (preset === 'warrior') {
      camera.position.set(-1.35, 1.35, 2.35);
      controls.target.set(-1.45, 1.02, 0.0);
    } else if (preset === 'innkeeper') {
      camera.position.set(0.0, 1.38, 2.25);
      controls.target.set(0.0, 1.05, 0.0);
    } else if (preset === 'sentinel') {
      camera.position.set(1.35, 1.35, 2.35);
      controls.target.set(1.45, 1.02, 0.0);
    }
    controls.update();
  };

  state.cycleAnimations = () => {
    for (const c of state.chars) {
      if (!c.mixer || c.clips.length === 0) continue;
      c.mixer.stopAllAction();
      c.activeIdx = (c.activeIdx + 1) % c.clips.length;
      c.mixer.clipAction(c.clips[c.activeIdx]).play();
      c.mixer.update(0.25);
    }
  };

  document.getElementById('btn-front')?.addEventListener('click', () => state.setPreset('front'));
  document.getElementById('btn-back')?.addEventListener('click', () => state.setPreset('back'));
  document.getElementById('btn-action')?.addEventListener('click', () => state.cycleAnimations());

  state.loadMs = Math.round(performance.now() - tStart);
  state.ready = true;
  (window as unknown as Record<string, unknown>).__LAB_E__ = state;
  updateHud(60, 16.6);
}

function updateHud(fps: number, frameMs: number) {
  const mem = (performance as unknown as { memory?: { usedJSHeapSize: number } }).memory;
  const heapMb = mem ? `${(mem.usedJSHeapSize / (1024 * 1024)).toFixed(1)} MB` : 'N/D';
  const animSummary = state.chars
    .map((c) => `${c.name.split(' ')[0]}: ${c.clips[c.activeIdx]?.name ?? 'Idle'}`)
    .join(' | ');
  statsEl.innerHTML = [
    `Proporção: 1:7,5 Adulto Humano | Rigging: 19 Ossos (SkinnedMesh)`,
    `Animações: ${animSummary}`,
    `Load: ${state.loadMs} ms | FPS: ${Math.round(fps)} (${frameMs.toFixed(1)} ms)`,
    `Draw Calls: ${renderer.info.render.calls} | Triângulos: ${renderer.info.render.triangles.toLocaleString()} | Heap: ${heapMb}`,
  ].join('<br>');
}

const clock = new THREE.Clock();
let hudTimer = 0;

function animate() {
  requestAnimationFrame(animate);
  if ((window as unknown as Record<string, unknown>).__CAPTURE_PAUSE__) return;
  const dt = Math.min(clock.getDelta(), 0.05);
  for (const c of state.chars) {
    if (c.mixer) c.mixer.update(dt);
  }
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
