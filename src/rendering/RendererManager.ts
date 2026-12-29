import * as THREE from 'three';
import { RGBELoader } from 'three/examples/jsm/loaders/RGBELoader.js';

export type GraphicsProfile = 'performance' | 'balanced' | 'cinematic';

export interface RenderTelemetry {
  backend: 'WebGPU' | 'WebGL 2';
  profile: GraphicsProfile;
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
  public rimFillLight!: THREE.DirectionalLight;
  public lightProbe!: THREE.LightProbe;
  public backend: 'WebGPU' | 'WebGL 2' = 'WebGL 2';
  public webGPUAvailable = false;
  public profile: GraphicsProfile = 'cinematic';
  public colorGradingEnabled = true;

  private canvas: HTMLCanvasElement;
  private fpsSamples: number[] = [];
  private lastTelemetry: RenderTelemetry = {
    backend: 'WebGL 2',
    profile: 'cinematic',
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
    this.scene.background = new THREE.Color(0x52627a);
    this.scene.fog = new THREE.FogExp2(0x9aa8bd, 0.0044);

    this.camera = new THREE.PerspectiveCamera(
      50,
      window.innerWidth / window.innerHeight,
      0.15,
      360,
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
    this.renderer.toneMappingExposure = 0.98;
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;

    // v4.2 Cinematic Late-Afternoon Golden-Hour Lighting:
    // Warm sun from upper-left/south-west illuminates Tavern facade, cobblestones, Citadel & snowy peaks!
    this.hemiLight = new THREE.HemisphereLight(0x9bb8e0, 0x3b3229, 0.62);
    this.scene.add(this.hemiLight);

    this.sunLight = new THREE.DirectionalLight(0xffa954, 3.5);
    this.sunLight.position.set(-40, 19.0, 22);
    this.sunLight.castShadow = true;
    this.sunLight.shadow.mapSize.set(2048, 2048);
    this.sunLight.shadow.camera.near = 2;
    this.sunLight.shadow.camera.far = 125;
    const d = 28;
    this.sunLight.shadow.camera.left = -d;
    this.sunLight.shadow.camera.right = d;
    this.sunLight.shadow.camera.top = d;
    this.sunLight.shadow.camera.bottom = -d;
    this.sunLight.shadow.bias = -0.00035;
    this.sunLight.shadow.normalBias = 0.022;
    this.scene.add(this.sunLight);
    this.scene.add(this.sunLight.target);

    // Cool sky bounce from opposite right side for rich warm-sun / cool-shadow contrast
    this.rimFillLight = new THREE.DirectionalLight(0x7ca1d6, 0.58);
    this.rimFillLight.position.set(30, 14, -18);
    this.scene.add(this.rimFillLight);

    // 4. Afterlight Spherical Harmonics LightProbe for coherent character lighting
    const sh = new THREE.SphericalHarmonics3();
    sh.coefficients[0].set(0.42, 0.37, 0.34); // Balanced DC ambient
    sh.coefficients[1].set(0.06, 0.11, 0.19); // Cool blue twilight zenith
    sh.coefficients[2].set(0.24, 0.13, 0.05); // Warm golden sunset horizon
    this.lightProbe = new THREE.LightProbe(sh, 0.68);
    this.scene.add(this.lightProbe);

    // 5. Load CC0 Golden-Hour Sunset HDRI (belfast_sunset_puresky) for realistic warm/cool PBR IBL
    await this.loadHDRI('/assets/textures/belfast_sunset_puresky_1k.hdr');

    this.setColorGradingEnabled(true);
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
          this.scene.backgroundBlurriness = 0.02;
          this.scene.backgroundIntensity = 0.92;
          this.scene.environmentIntensity = 0.62;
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

  public setProfile(profile: GraphicsProfile): void {
    this.profile = profile;
    if (profile === 'performance') {
      this.renderer.setPixelRatio(1);
      this.sunLight.shadow.mapSize.set(1024, 1024);
    } else if (profile === 'balanced') {
      this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5));
      this.sunLight.shadow.mapSize.set(1024, 1024);
    } else {
      this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
      this.sunLight.shadow.mapSize.set(2048, 2048);
    }
    this.sunLight.shadow.map?.dispose();
    this.sunLight.shadow.map = null;
  }

  public setColorGradingEnabled(enabled: boolean): void {
    this.colorGradingEnabled = enabled;
    // Subtle cinematic golden-hour contrast & warmth grade on canvas (zero extra GPU pass!)
    this.canvas.style.filter = enabled
      ? 'contrast(1.07) saturate(1.06) brightness(1.01)'
      : 'none';
  }

  public setInteriorAtmosphere(isInterior: boolean): void {
    if (isInterior) {
      this.scene.fog = new THREE.FogExp2(0x160e0a, 0.032);
      this.sunLight.intensity = 0.15;
      this.hemiLight.intensity = 0.26;
      this.rimFillLight.intensity = 0.12;
      this.lightProbe.intensity = 0.25;
      this.scene.environmentIntensity = 0.22;
      this.renderer.toneMappingExposure = 1.04;
    } else {
      this.scene.fog = new THREE.FogExp2(0x7c5d4c, 0.0115);
      this.sunLight.intensity = 3.15;
      this.hemiLight.intensity = 0.42;
      this.rimFillLight.intensity = 0.58;
      this.lightProbe.intensity = 0.65;
      this.scene.environmentIntensity = 0.62;
      this.renderer.toneMappingExposure = 0.96;
    }
  }

  public updateSunTarget(playerPos: THREE.Vector3): void {
    this.sunLight.target.position.copy(playerPos);
    this.sunLight.position.set(playerPos.x + 38, playerPos.y + 17, playerPos.z - 26);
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
      profile: this.profile,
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
