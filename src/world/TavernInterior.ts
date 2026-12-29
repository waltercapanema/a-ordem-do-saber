import * as THREE from 'three';
import { AssetLoader } from '@/characters/AssetLoader';
import { MaterialLibrary } from '@/rendering/MaterialLibrary';

/**
 * Cozy, candlelit interior of "Taverna do Códice" located at x = 90, z = 0
 * so entering and exiting the tavern is instantaneous with zero reload flicker.
 */
export class TavernInterior {
  public group = new THREE.Group();
  public readonly origin = new THREE.Vector3(90, 0, 0);
  public readonly playerEntryPos = new THREE.Vector3(90, 0, 3.2);
  public readonly aldricPos = new THREE.Vector3(90, 0, -2.6);
  public readonly dialogueCamPos = new THREE.Vector3(91.85, 2.05, 1.35);
  public readonly dialogueLookPos = new THREE.Vector3(90.0, 1.55, -2.4);

  private aldricMixer: THREE.AnimationMixer | null = null;
  private aldricActions = new Map<string, THREE.AnimationAction>();
  private candleLights: { light: THREE.PointLight; base: number; phase: number }[] = [];

  constructor() {
    this.group.name = 'TavernaInterior';
    this.group.position.copy(this.origin);
    this.group.visible = false;
  }

  public async build(
    scene: THREE.Scene,
    assetLoader: AssetLoader,
    materials: MaterialLibrary,
    atmosphere?: { addLanternHalo: (pos: THREE.Vector3, interior?: boolean, scale?: number) => void },
  ): Promise<void> {
    const stoneMat = materials.getPBRMaterial('stone_wall', 3, 2, { roughness: 0.92, color: 0xb8a998 });
    const floorMat = materials.getPBRMaterial('wood_planks', 5, 5, { roughness: 0.74, color: 0x7c5536 });
    const woodMat = materials.getPBRMaterial('wood_planks', 3, 2, { roughness: 0.80, color: 0x6b472d });
    const counterMat = materials.getPBRMaterial('wood_planks', 2, 1, { roughness: 0.65, color: 0x573721 });

    const W = 12;
    const D = 11;
    const H = 4.6;

    // Floor & Ceiling
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(W, D), floorMat);
    floor.rotation.x = -Math.PI / 2;
    floor.receiveShadow = true;
    this.group.add(floor);

    const ceiling = new THREE.Mesh(new THREE.PlaneGeometry(W, D), woodMat);
    ceiling.rotation.x = Math.PI / 2;
    ceiling.position.y = H;
    this.group.add(ceiling);

    // Exposed oak ceiling beams
    for (let z = -4; z <= 4; z += 2) {
      const beam = new THREE.Mesh(new THREE.BoxGeometry(W, 0.26, 0.28), counterMat);
      beam.position.set(0, H - 0.14, z);
      this.group.add(beam);
    }

    // Four Stone Walls
    const backWall = new THREE.Mesh(new THREE.PlaneGeometry(W, H), stoneMat);
    backWall.position.set(0, H / 2, -D / 2);
    backWall.receiveShadow = true;
    this.group.add(backWall);

    const frontWall = new THREE.Mesh(new THREE.PlaneGeometry(W, H), stoneMat);
    frontWall.rotation.y = Math.PI;
    frontWall.position.set(0, H / 2, D / 2);
    this.group.add(frontWall);

    const leftWall = new THREE.Mesh(new THREE.PlaneGeometry(D, H), stoneMat);
    leftWall.rotation.y = Math.PI / 2;
    leftWall.position.set(-W / 2, H / 2, 0);
    this.group.add(leftWall);

    const rightWall = new THREE.Mesh(new THREE.PlaneGeometry(D, H), stoneMat);
    rightWall.rotation.y = -Math.PI / 2;
    rightWall.position.set(W / 2, H / 2, 0);
    this.group.add(rightWall);

    // Carved Wooden Bar Counter with vertical paneling trim
    const counter = new THREE.Mesh(new THREE.BoxGeometry(5.6, 1.12, 0.95), counterMat);
    counter.position.set(0, 0.56, -1.35);
    counter.castShadow = true;
    counter.receiveShadow = true;
    this.group.add(counter);

    const counterTop = new THREE.Mesh(new THREE.BoxGeometry(5.85, 0.10, 1.15), woodMat);
    counterTop.position.set(0, 1.14, -1.35);
    this.group.add(counterTop);

    // Stone Fireplace Hearth with recessed dark firebox, wooden mantel, charred oak logs, and glowing embers
    const hearth = new THREE.Mesh(new THREE.BoxGeometry(1.1, 2.8, 2.5), stoneMat);
    hearth.position.set(-W / 2 + 0.55, 1.4, -1.0);
    this.group.add(hearth);

    const mantel = new THREE.Mesh(new THREE.BoxGeometry(1.32, 0.16, 2.75), counterMat);
    mantel.position.set(-W / 2 + 0.62, 1.62, -1.0);
    this.group.add(mantel);

    const firebox = new THREE.Mesh(
      new THREE.BoxGeometry(0.32, 0.95, 1.35),
      new THREE.MeshStandardMaterial({ color: 0x120b08, roughness: 0.98 }),
    );
    firebox.position.set(-W / 2 + 0.98, 0.52, -1.0);
    this.group.add(firebox);

    const logMat = new THREE.MeshStandardMaterial({ color: 0x2a180e, roughness: 0.95 });
    for (const [lz, rx] of [[-1.18, 0.25], [-0.82, -0.25], [-1.0, 0.0]]) {
      const log = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.09, 0.95, 8), logMat);
      log.rotation.set(Math.PI / 2 + rx, 0, 0.15);
      log.position.set(-W / 2 + 1.08, 0.22, lz);
      this.group.add(log);
    }

    const embers = new THREE.Mesh(
      new THREE.BoxGeometry(0.18, 0.18, 1.05),
      new THREE.MeshStandardMaterial({
        color: 0xcc3a08,
        emissive: 0xe6450a,
        emissiveIntensity: 1.45,
        roughness: 0.7,
      }),
    );
    embers.position.set(-W / 2 + 1.08, 0.14, -1.0);
    this.group.add(embers);

    // Authentic Crimson & Gold Ordem do Saber Heraldic Tapestry behind Mestre Aldric
    const tapestryTex = new THREE.TextureLoader().load('/assets/textures/ordem_crimson_cloak_emblem.png');
    tapestryTex.colorSpace = THREE.SRGBColorSpace;
    const banner = new THREE.Mesh(
      new THREE.PlaneGeometry(1.45, 2.25),
      new THREE.MeshStandardMaterial({ map: tapestryTex, roughness: 0.86, side: THREE.DoubleSide }),
    );
    banner.position.set(0, 2.75, -D / 2 + 0.08);
    this.group.add(banner);

    const rod = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.035, 1.68, 8), counterMat);
    rod.rotation.z = Math.PI / 2;
    rod.position.set(0, 3.88, -D / 2 + 0.09);
    this.group.add(rod);

    // Load real Poly Haven CC0 Interior Props + Rigged Mestre Aldric + v5.0 Stools & Benches
    const [table, bookshelf, books, candles, chandelier, barrel, aldric, stool, bench] = await Promise.all([
      assetLoader.load('/assets/buildings/tavern_table/WoodenTable_01_1k.gltf', false),
      assetLoader.load('/assets/buildings/bookshelf/wooden_bookshelf_worn_1k.gltf', false),
      assetLoader.load('/assets/buildings/books/book_encyclopedia_set_01_1k.gltf', false),
      assetLoader.load('/assets/buildings/candleholders/brass_candleholders_1k.gltf', false),
      assetLoader.load('/assets/buildings/chandelier/lantern_chandelier_01_1k.gltf', false),
      assetLoader.load('/assets/environments/barrel/wine_barrel_01_1k.gltf', false),
      assetLoader.load('/assets/characters/mestre_aldric.glb', true),
      assetLoader.load('/assets/v5_source/wooden_stool_01/wooden_stool_01_1k.gltf', false),
      assetLoader.load('/assets/v5_source/painted_wooden_bench/painted_wooden_bench_1k.gltf', false),
    ]);

    // Populated Bookshelves flanking the back wall (with real legal codices on shelves!)
    for (const x of [-3.4, 3.4]) {
      const bs = bookshelf.scene.clone(true);
      bs.position.set(x, 0, -D / 2 + 0.55);
      bs.scale.setScalar(1.25);
      this.group.add(bs);
      for (const sy of [0.62, 1.18, 1.74]) {
        const sb = books.scene.clone(true);
        sb.position.set(x, sy, -D / 2 + 0.58);
        sb.scale.setScalar(1.35);
        this.group.add(sb);
      }
    }

    // Wooden tables, benches, stools & legal codices (cleanly separated from brass candleholders!)
    for (const [x, z] of [
      [-3.2, 2.0],
      [3.3, 1.8],
    ]) {
      const tb = table.scene.clone(true);
      tb.position.set(x, 0, z);
      tb.scale.setScalar(1.1);
      this.group.add(tb);

      const bn = bench.scene.clone(true);
      bn.position.set(x, 0, z + 0.92);
      bn.scale.setScalar(1.05);
      this.group.add(bn);

      const st = stool.scene.clone(true);
      st.position.set(x - 0.95, 0, z);
      st.scale.setScalar(1.1);
      this.group.add(st);

      const bk = books.scene.clone(true);
      bk.position.set(x - 0.45, 0.80, z - 0.15);
      bk.scale.setScalar(1.15);
      this.group.add(bk);

      const cd = candles.scene.clone(true);
      cd.position.set(x + 0.42, 0.80, z + 0.12);
      cd.scale.setScalar(1.15);
      this.group.add(cd);
    }

    // Bar stools lined along the wooden tavern counter
    for (const sx of [-1.8, -0.5, 0.8, 2.0]) {
      const st = stool.scene.clone(true);
      st.position.set(sx, 0, -0.55);
      st.scale.setScalar(1.15);
      this.group.add(st);
    }

    // Legal codices & candleholder on the main counter
    const counterBooks = books.scene.clone(true);
    counterBooks.position.set(1.35, 1.19, -1.25);
    counterBooks.scale.setScalar(1.25);
    this.group.add(counterBooks);

    const counterCandles = candles.scene.clone(true);
    counterCandles.position.set(-1.35, 1.19, -1.25);
    counterCandles.scale.setScalar(1.20);
    this.group.add(counterCandles);

    // Overhead Chandelier
    const ch = chandelier.scene;
    ch.position.set(0, 3.35, 0.4);
    ch.scale.setScalar(1.4);
    this.group.add(ch);

    // Wine barrel in corner
    const br = barrel.scene;
    br.position.set(4.6, 0, -3.4);
    this.group.add(br);

    // Rigged NPC Mestre Aldric behind counter
    const aldricObj = aldric.scene;
    aldricObj.position.set(0, 0, -2.55);
    this.group.add(aldricObj);
    this.aldricMixer = new THREE.AnimationMixer(aldricObj);
    for (const clip of aldric.animations) {
      const act = this.aldricMixer.clipAction(clip);
      this.aldricActions.set(clip.name, act);
      const low = clip.name.toLowerCase();
      if (low.includes('idle') && !this.aldricActions.has('Idle')) this.aldricActions.set('Idle', act);
      if ((low.includes('talk') || low.includes('agree')) && !this.aldricActions.has('Talk')) {
        this.aldricActions.set('Talk', act);
      }
    }
    this.setAldricTalking(false);
    this.aldricMixer.update(0.1);

    // Warm candlelight & fireplace lights
    const lightSpecs: [number, number, number, number, number][] = [
      [0, 3.1, 0.4, 0xffb35c, 12.0], // chandelier
      [-4.6, 1.1, -1.0, 0xff7728, 14.0], // fireplace
      [-1.3, 1.75, -1.2, 0xffbc6b, 6.0], // counter candle
      [0.2, 2.3, -2.2, 0xffd2a0, 5.5], // soft key light on Mestre Aldric
    ];
    lightSpecs.forEach(([x, y, z, col, intensity], i) => {
      const l = new THREE.PointLight(col, intensity, 16, 1.5);
      l.position.set(x, y, z);
      this.group.add(l);
      this.candleLights.push({ light: l, base: intensity, phase: i * 1.9 });
      if (atmosphere && i < 3) {
        atmosphere.addLanternHalo(
          new THREE.Vector3(this.origin.x + x, y, this.origin.z + z),
          true,
          i === 0 ? 1.6 : 0.95,
        );
      }
    });

    scene.add(this.group);
  }

  public setVisible(visible: boolean): void {
    this.group.visible = visible;
  }

  public setAldricTalking(talking: boolean): void {
    const target = this.aldricActions.get(talking ? 'Talk' : 'Idle');
    const other = this.aldricActions.get(talking ? 'Idle' : 'Talk');
    if (other) other.fadeOut(0.2);
    if (target) target.reset().fadeIn(0.2).play();
  }

  public update(dt: number, elapsed: number): void {
    if (!this.group.visible) return;
    if (this.aldricMixer) this.aldricMixer.update(dt);
    for (const c of this.candleLights) {
      c.light.intensity = c.base + Math.sin(elapsed * 8.2 + c.phase) * 0.9;
    }
  }
}
