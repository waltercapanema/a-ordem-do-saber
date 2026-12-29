import * as THREE from 'three';

interface SmokePuff {
  sprite: THREE.Sprite;
  origin: THREE.Vector3;
  age: number;
  maxAge: number;
  driftX: number;
  driftZ: number;
}

/**
 * Cinematic medieval atmosphere layer:
 * - Volumetric sunbeam god-ray shafts filtering between rooftops
 * - Rising chimney smoke puffs
 * - Sunlit golden dust motes in the village plaza
 * - Warm radial glow halos around street lanterns and tavern candles
 */
export class AtmosphereSystem {
  public exteriorGroup = new THREE.Group();
  public interiorGroup = new THREE.Group();
  private smokePuffs: SmokePuff[] = [];
  private dustPoints!: THREE.Points;
  private dustBaseY!: Float32Array;
  private emberPoints!: THREE.Points;
  private godRays: THREE.Mesh[] = [];
  private lanternHalos: { sprite: THREE.Sprite; baseScale: number; phase: number }[] = [];
  private enabled = true;

  constructor(scene: THREE.Scene) {
    this.exteriorGroup.name = 'ExteriorAtmosphere';
    this.interiorGroup.name = 'InteriorAtmosphere';
    this.interiorGroup.visible = false;

    this.buildGodRays();
    this.buildChimneySmoke();
    this.buildGoldenDustMotes();
    this.buildInteriorEmbers();

    scene.add(this.exteriorGroup);
    scene.add(this.interiorGroup);
  }

  private createRadialGlowTexture(innerRGBA: string, midRGBA: string): THREE.CanvasTexture {
    const c = document.createElement('canvas');
    c.width = 128;
    c.height = 128;
    const ctx = c.getContext('2d')!;
    const grad = ctx.createRadialGradient(64, 64, 2, 64, 64, 62);
    grad.addColorStop(0, innerRGBA);
    grad.addColorStop(0.35, midRGBA);
    grad.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, 128, 128);
    const tex = new THREE.CanvasTexture(c);
    tex.colorSpace = THREE.SRGBColorSpace;
    return tex;
  }

  private createGodRayTexture(): THREE.CanvasTexture {
    const c = document.createElement('canvas');
    c.width = 128;
    c.height = 256;
    const ctx = c.getContext('2d')!;
    const grad = ctx.createLinearGradient(0, 0, 0, 256);
    grad.addColorStop(0, 'rgba(255, 206, 138, 0.0)');
    grad.addColorStop(0.25, 'rgba(255, 198, 124, 0.14)');
    grad.addColorStop(0.75, 'rgba(255, 182, 102, 0.06)');
    grad.addColorStop(1, 'rgba(255, 170, 90, 0.0)');
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, 128, 256);

    // Soft horizontal fade on left/right edges
    const hMask = ctx.createLinearGradient(0, 0, 128, 0);
    hMask.addColorStop(0, 'rgba(0,0,0,1)');
    hMask.addColorStop(0.25, 'rgba(0,0,0,0)');
    hMask.addColorStop(0.75, 'rgba(0,0,0,0)');
    hMask.addColorStop(1, 'rgba(0,0,0,1)');
    ctx.globalCompositeOperation = 'destination-out';
    ctx.fillStyle = hMask;
    ctx.fillRect(0, 0, 128, 256);

    const tex = new THREE.CanvasTexture(c);
    tex.colorSpace = THREE.SRGBColorSpace;
    return tex;
  }

  private buildGodRays(): void {
    const rayTex = this.createGodRayTexture();
    const mat = new THREE.MeshBasicMaterial({
      map: rayTex,
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
      side: THREE.DoubleSide,
      opacity: 0.55,
    });

    // Positioned strictly in the open central street corridor above rooflines (no geometry clipping)
    const raySpecs = [
      { pos: [0.0, 15.5, 6.0], rotZ: -0.34, rotY: 0.12, w: 4.8, h: 16.0 },
      { pos: [-0.8, 16.0, -14.0], rotZ: -0.32, rotY: -0.08, w: 5.2, h: 16.5 },
    ];

    for (const s of raySpecs) {
      const mesh = new THREE.Mesh(new THREE.PlaneGeometry(s.w, s.h), mat);
      mesh.position.set(s.pos[0], s.pos[1], s.pos[2]);
      mesh.rotation.set(0.12, s.rotY, s.rotZ);
      this.exteriorGroup.add(mesh);
      this.godRays.push(mesh);
    }
  }

  private buildChimneySmoke(): void {
    const smokeTex = this.createRadialGlowTexture(
      'rgba(215, 205, 195, 0.28)',
      'rgba(180, 175, 170, 0.12)',
    );
    const chimneys = [
      new THREE.Vector3(-12.0, 10.8, 3.8), // Tavern chimney
      new THREE.Vector3(11.5, 9.5, 13.0),
      new THREE.Vector3(11.8, 9.2, -12.0),
      new THREE.Vector3(-11.2, 9.5, -11.5),
    ];

    for (const origin of chimneys) {
      for (let i = 0; i < 6; i++) {
        const mat = new THREE.SpriteMaterial({
          map: smokeTex,
          transparent: true,
          depthWrite: false,
          opacity: 0.35,
        });
        const sprite = new THREE.Sprite(mat);
        const puff: SmokePuff = {
          sprite,
          origin: origin.clone(),
          age: (i / 6) * 6.0,
          maxAge: 6.0,
          driftX: 0.35 + Math.random() * 0.25,
          driftZ: -0.25 + Math.random() * 0.2,
        };
        this.exteriorGroup.add(sprite);
        this.smokePuffs.push(puff);
      }
    }
  }

  private buildGoldenDustMotes(): void {
    const count = 140;
    const pos = new Float32Array(count * 3);
    this.dustBaseY = new Float32Array(count);
    for (let i = 0; i < count; i++) {
      pos[i * 3] = (Math.random() - 0.5) * 26;
      const y = 0.7 + Math.random() * 6.5;
      pos[i * 3 + 1] = y;
      this.dustBaseY[i] = y;
      pos[i * 3 + 2] = -22 + Math.random() * 44;
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    const dustTex = this.createRadialGlowTexture(
      'rgba(255, 232, 185, 0.85)',
      'rgba(255, 198, 120, 0.25)',
    );
    const mat = new THREE.PointsMaterial({
      color: 0xffdfa8,
      map: dustTex,
      size: 0.14,
      transparent: true,
      opacity: 0.35,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
    });
    this.dustPoints = new THREE.Points(geo, mat);
    this.exteriorGroup.add(this.dustPoints);
  }

  private buildInteriorEmbers(): void {
    const count = 48;
    const pos = new Float32Array(count * 3);
    for (let i = 0; i < count; i++) {
      pos[i * 3] = 85.2 + (Math.random() - 0.5) * 1.4;
      pos[i * 3 + 1] = 0.4 + Math.random() * 2.4;
      pos[i * 3 + 2] = -1.0 + (Math.random() - 0.5) * 1.8;
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    const emberTex = this.createRadialGlowTexture(
      'rgba(255, 175, 85, 0.95)',
      'rgba(255, 95, 30, 0.35)',
    );
    const mat = new THREE.PointsMaterial({
      color: 0xff8a3d,
      map: emberTex,
      size: 0.11,
      transparent: true,
      opacity: 0.72,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
    });
    this.emberPoints = new THREE.Points(geo, mat);
    this.interiorGroup.add(this.emberPoints);
  }

  public addLanternHalo(pos: THREE.Vector3, interior = false, scale = 1.45): void {
    const tex = this.createRadialGlowTexture(
      'rgba(255, 224, 155, 0.85)',
      'rgba(255, 156, 62, 0.28)',
    );
    const mat = new THREE.SpriteMaterial({
      map: tex,
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
    });
    const sprite = new THREE.Sprite(mat);
    sprite.position.copy(pos);
    sprite.scale.setScalar(scale);
    (interior ? this.interiorGroup : this.exteriorGroup).add(sprite);
    this.lanternHalos.push({ sprite, baseScale: scale, phase: Math.random() * Math.PI * 2 });
  }

  public setInteriorMode(isInterior: boolean): void {
    this.exteriorGroup.visible = this.enabled && !isInterior;
    this.interiorGroup.visible = this.enabled && isInterior;
  }

  public setEnabled(enabled: boolean, isInterior = false): void {
    this.enabled = enabled;
    this.exteriorGroup.visible = enabled && !isInterior;
    this.interiorGroup.visible = enabled && isInterior;
  }

  public update(dt: number, elapsed: number): void {
    if (!this.enabled) return;

    // Update rising chimney smoke
    for (const p of this.smokePuffs) {
      p.age += dt;
      if (p.age >= p.maxAge) p.age = 0;
      const t = p.age / p.maxAge;
      p.sprite.position.set(
        p.origin.x + t * 2.4 * p.driftX + Math.sin(elapsed + p.age) * 0.25,
        p.origin.y + t * 5.2,
        p.origin.z + t * 2.0 * p.driftZ,
      );
      const s = 0.8 + t * 2.6;
      p.sprite.scale.set(s, s, 1);
      (p.sprite.material as THREE.SpriteMaterial).opacity = Math.sin(t * Math.PI) * 0.34;
    }

    // Gentle drift on sunlit dust motes
    if (this.exteriorGroup.visible) {
      const attr = this.dustPoints.geometry.getAttribute('position') as THREE.BufferAttribute;
      for (let i = 0; i < attr.count; i++) {
        attr.setY(i, this.dustBaseY[i] + Math.sin(elapsed * 0.8 + i) * 0.28);
      }
      attr.needsUpdate = true;
    }

    // Rising fireplace embers in tavern
    if (this.interiorGroup.visible) {
      const attr = this.emberPoints.geometry.getAttribute('position') as THREE.BufferAttribute;
      for (let i = 0; i < attr.count; i++) {
        let y = attr.getY(i) + dt * (0.45 + (i % 5) * 0.12);
        if (y > 2.8) y = 0.4;
        attr.setY(i, y);
      }
      attr.needsUpdate = true;
    }

    // Subtle breathing glow on lantern halos
    for (const h of this.lanternHalos) {
      const pulse = 1.0 + Math.sin(elapsed * 6.4 + h.phase) * 0.08;
      h.sprite.scale.setScalar(h.baseScale * pulse);
    }
  }
}
