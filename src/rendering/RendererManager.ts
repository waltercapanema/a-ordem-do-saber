import * as THREE from 'three';
import { RGBELoader } from 'three/examples/jsm/loaders/RGBELoader.js';

export interface RenderTelemetry {
  backend: 'WebGPU' | 'WebGL 2';
  fps: number;
  frameMs: number;
  drawCalls: number;
  triangles: number;
  geometries: number;
  textures: number;
}

export class RendererManager {
  public renderer!: THREE.WebGLRenderer;
  public scene: THREE.Scene;
  public camera: THREE.PerspectiveCamera;
  public sunLight!: THREE.DirectionalLight;
  public hemiLight!: THREE.HemisphereLight;
  public backend: 'WebGPU' | 'WebGL 2' = 'WebGL 2';
  public webGPUAvailable = false;

  private canvas: HTMLCanvasElement;
  private fpsSamples: number[] = [];
  private lastTelemetry: RenderTelemetry = {
    backend: 'WebGL 2',
    fps: 60,
    frameMs: 16.6,
    drawCalls: 0,
    triangles: 0,
    geometries: 0,
    textures: 0,
  };

  constructor(canvas: HTMLCanvasElement) {
    this.canvas = canvas;
    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(0x2a2330);
    this.scene.fog = new THREE.FogExp2(0x8e6b56, 0.0105);

    this.camera = new THREE.PerspectiveCamera(
      52,
      window.innerWidth / window.innerHeight,
      0.15,
      260,
    );
  }

  public async init(): Promise<void> {
    this.webGPUAvailable = typeof navigator !== 'undefined' && 'gpu' in navigator;

    try {
      this.renderer = new THREE.WebGLRenderer({
        canvas: this.canvas,
        antialias: true,
        powerPreference: 'high-performance',
        failIfMajorPerformanceCaveat: false,
      });
    } catch {
      this.renderer = new THREE.WebGLRenderer({
        canvas: this.canvas,
        antialias: false,
        powerPreference: 'default',
        failIfMajorPerformanceCaveat: false,
      });
    }

    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    this.renderer.setSize(window.innerWidth, window.innerHeight);
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.04;
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;

    // Golden Hour Hemisphere + Warm Low Directional Sun contrasting with Cool Shadow Fill
    this.hemiLight = new THREE.HemisphereLight(0xffcf96, 0x3b4d6b, 0.65);
    this.scene.add(this.hemiLight);

    this.sunLight = new THREE.DirectionalLight(0xffb46b, 2.65);
    this.sunLight.position.set(34, 24, -28);
    this.sunLight.castShadow = true;
    this.sunLight.shadow.mapSize.set(2048, 2048);
    this.sunLight.shadow.camera.near = 2;
    this.sunLight.shadow.camera.far = 115;
    const d = 42;
    this.sunLight.shadow.camera.left = -d;
    this.sunLight.shadow.camera.right = d;
    this.sunLight.shadow.camera.top = d;
    this.sunLight.shadow.camera.bottom = -d;
    this.sunLight.shadow.bias = -0.00045;
    this.sunLight.shadow.normalBias = 0.025;
    this.scene.add(this.sunLight);
    this.scene.add(this.sunLight.target);

    // Subtle cool twilight bounce light from opposite side for cinematic contrast
    const rimFill = new THREE.DirectionalLight(0x6e90c4, 0.45);
    rimFill.position.set(-28, 14, 25);
    this.scene.add(rimFill);

    // Load CC0 Sunset HDRI for realistic IBL reflections on armor, wet cobblestones, and water
    await this.loadHDRI('/assets/textures/hdri_sunset.hdr');

    window.addEventListener('resize', () => this.onResize());
  }

  private async loadHDRI(url: string): Promise<void> {
    return new Promise((resolve) => {
      const pmrem = new THREE.PMREMGenerator(this.renderer);
      pmrem.compileEquirectangularShader();
      new RGBELoader().load(
        url,
        (hdrTex) => {
          const envRT = pmrem.fromEquirectangular(hdrTex);
          this.scene.environment = envRT.texture;
          this.scene.background = envRT.texture;
          this.scene.backgroundBlurriness = 0.08;
          this.scene.backgroundIntensity = 0.78;
          this.scene.environmentIntensity = 0.72;
          hdrTex.dispose();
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
  }

  public setInteriorAtmosphere(isInterior: boolean): void {
    if (isInterior) {
      this.scene.fog = new THREE.FogExp2(0x1b120d, 0.026);
      this.sunLight.intensity = 0.25;
      this.hemiLight.intensity = 0.34;
      this.scene.environmentIntensity = 0.28;
      this.renderer.toneMappingExposure = 1.05;
    } else {
      this.scene.fog = new THREE.FogExp2(0x8e6b56, 0.0105);
      this.sunLight.intensity = 2.65;
      this.hemiLight.intensity = 0.65;
      this.scene.environmentIntensity = 0.72;
      this.renderer.toneMappingExposure = 1.04;
    }
  }

  public updateSunTarget(playerPos: THREE.Vector3): void {
    this.sunLight.target.position.copy(playerPos);
    this.sunLight.position.set(playerPos.x + 34, playerPos.y + 24, playerPos.z - 28);
  }

  public render(dt: number): void {
    const t0 = performance.now();
    this.renderer.render(this.scene, this.camera);
    const frameMs = Math.max(0.1, performance.now() - t0);
    const instantFps = dt > 0 ? 1 / dt : 60;
    this.fpsSamples.push(instantFps);
    if (this.fpsSamples.length > 30) this.fpsSamples.shift();
    const avgFps = this.fpsSamples.reduce((a, b) => a + b, 0) / this.fpsSamples.length;

    const info = this.renderer.info;
    this.lastTelemetry = {
      backend: this.backend,
      fps: Math.round(avgFps),
      frameMs: Number(frameMs.toFixed(1)),
      drawCalls: info.render.calls,
      triangles: info.render.triangles,
      geometries: info.memory.geometries,
      textures: info.memory.textures,
    };
  }

  public getTelemetry(): RenderTelemetry {
    return this.lastTelemetry;
  }

  private onResize(): void {
    const w = window.innerWidth;
    const h = window.innerHeight;
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
    this.renderer.setSize(w, h);
  }
}
