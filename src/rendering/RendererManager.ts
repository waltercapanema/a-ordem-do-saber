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
  // Supports both classic WebGLRenderer and Three.js WebGPURenderer (three/webgpu)
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  public renderer!: any;
  public scene: THREE.Scene;
  public camera: THREE.PerspectiveCamera;
  public sunLight!: THREE.DirectionalLight;
  public hemiLight!: THREE.HemisphereLight;
  public rimFillLight!: THREE.DirectionalLight;
  public lightProbe!: THREE.LightProbe;
  public backend: 'WebGPU' | 'WebGL 2' = 'WebGL 2';
  public backendDetail = 'WebGL 2 (Classic)';
  public isWebGPURenderer = false;
  public isNativeWebGPU = false;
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
    this.scene.fog = new THREE.FogExp2(0x9cb0cc, 0.0046);

    this.camera = new THREE.PerspectiveCamera(
      50,
      window.innerWidth / window.innerHeight,
      0.15,
      360,
    );
  }

  public async init(): Promise<void> {
    this.webGPUAvailable = typeof navigator !== 'undefined' && 'gpu' in navigator;
    const params = typeof window !== 'undefined' ? new URLSearchParams(window.location.search) : null;
    const requested = params?.get('renderer')?.toLowerCase();
    // Use WebGPURenderer when explicitly requested (?renderer=webgpu) OR when native WebGPU is available and not forced to webgl2
    const wantWebGPU = requested === 'webgpu' || (requested !== 'webgl2' && this.webGPUAvailable);

    if (wantWebGPU) {
      try {
        // eslint-disable-next-line @typescript-eslint/no-explicit-any
        const ThreeWebGPU: any = await import('three/webgpu');
        const gpuRenderer = new ThreeWebGPU.WebGPURenderer({
          canvas: this.canvas,
          antialias: true,
        });
        gpuRenderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
        gpuRenderer.setSize(window.innerWidth, window.innerHeight);
        gpuRenderer.shadowMap.enabled = true;
        gpuRenderer.toneMapping = THREE.ACESFilmicToneMapping;
        gpuRenderer.toneMappingExposure = 1.04;
        gpuRenderer.outputColorSpace = THREE.SRGBColorSpace;
        await gpuRenderer.init();
        this.renderer = gpuRenderer;
        this.isWebGPURenderer = true;
        this.isNativeWebGPU = Boolean(gpuRenderer.backend && gpuRenderer.backend.isWebGPUBackend);
        this.backend = this.isNativeWebGPU ? 'WebGPU' : 'WebGL 2';
        this.backendDetail = this.isNativeWebGPU
          ? 'WebGPU (Native)'
          : 'WebGPURenderer (WebGL2 NodeBackend Fallback)';
      } catch (err) {
        console.warn('[RendererManager] WebGPURenderer unavailable, falling back to WebGL 2:', err);
        this.isWebGPURenderer = false;
      }
    }

    if (!this.isWebGPURenderer) {
      try {
        this.renderer = new THREE.WebGLRenderer({
          canvas: this.canvas,
          antialias: true,
          powerPreference: 'high-performance',
          failIfMajorPerformanceCaveat: false,
          preserveDrawingBuffer: true,
        });
      } catch {
        this.renderer = new THREE.WebGLRenderer({
          canvas: this.canvas,
          antialias: false,
          powerPreference: 'default',
          failIfMajorPerformanceCaveat: false,
          preserveDrawingBuffer: true,
        });
      }
      this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
      this.renderer.setSize(window.innerWidth, window.innerHeight);
      this.renderer.shadowMap.enabled = true;
      this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
      this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
      this.renderer.toneMappingExposure = 1.04;
      this.renderer.outputColorSpace = THREE.SRGBColorSpace;
      this.backend = 'WebGL 2';
      this.backendDetail = 'WebGL 2 (Classic)';
    }

    // v6.0 Rebalanced Late-Afternoon Golden-Hour Lighting (warm sun + cool sky bounce + LightProbe)
    this.hemiLight = new THREE.HemisphereLight(0x9ec0ec, 0x3b3026, 0.68);
    this.scene.add(this.hemiLight);

    this.sunLight = new THREE.DirectionalLight(0xffb566, 3.6);
    this.sunLight.position.set(-40, 19.5, 22);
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

    this.rimFillLight = new THREE.DirectionalLight(0x7ea5db, 0.62);
    this.rimFillLight.position.set(30, 14, -18);
    this.scene.add(this.rimFillLight);

    const sh = new THREE.SphericalHarmonics3();
    sh.coefficients[0].set(0.44, 0.39, 0.36);
    sh.coefficients[1].set(0.06, 0.12, 0.20);
    sh.coefficients[2].set(0.25, 0.14, 0.06);
    this.lightProbe = new THREE.LightProbe(sh, 0.72);
    this.scene.add(this.lightProbe);

    await this.loadHDRI('/assets/textures/belfast_sunset_puresky_1k.hdr');

    this.setColorGradingEnabled(true);
    window.addEventListener('resize', () => this.onResize());
  }

  private async loadHDRI(url: string): Promise<void> {
    if (this.isWebGPURenderer) {
      return new Promise((resolve) => {
        new RGBELoader().load(
          url,
          (hdrTex) => {
            hdrTex.mapping = THREE.EquirectangularReflectionMapping;
            this.scene.environment = hdrTex;
            this.scene.background = hdrTex;
            this.scene.backgroundBlurriness = 0.02;
            this.scene.backgroundIntensity = 0.94;
            this.scene.environmentIntensity = 0.66;
            resolve();
          },
          undefined,
          () => resolve(),
        );
      });
    }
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
          this.scene.backgroundIntensity = 0.94;
          this.scene.environmentIntensity = 0.66;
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

  public getMaxAnisotropy(): number {
    if (this.isWebGPURenderer) {
      return typeof this.renderer.getMaxAnisotropy === 'function'
        ? this.renderer.getMaxAnisotropy()
        : 8;
    }
    return this.renderer.capabilities?.getMaxAnisotropy?.() ?? 8;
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
      this.scene.fog = new THREE.FogExp2(0x9cb0cc, 0.0046);
      this.sunLight.intensity = 3.6;
      this.hemiLight.intensity = 0.68;
      this.rimFillLight.intensity = 0.62;
      this.lightProbe.intensity = 0.72;
      this.scene.environmentIntensity = 0.66;
      this.renderer.toneMappingExposure = 1.04;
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
      drawCalls: info?.render?.calls ?? 0,
      triangles: info?.render?.triangles ?? 0,
      geometries: info?.memory?.geometries ?? 0,
      textures: info?.memory?.textures ?? 0,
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
