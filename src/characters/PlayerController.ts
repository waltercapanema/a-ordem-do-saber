import * as THREE from 'three';
import { AssetLoader } from './AssetLoader';
import { InputManager } from '@/core/InputManager';
import { PhysicsWorld } from '@/physics/PhysicsWorld';
import { ThirdPersonCamera } from './ThirdPersonCamera';
import { EventBus } from '@/core/EventBus';

export type PlayerAnimState =
  | 'Idle'
  | 'Walk'
  | 'Run'
  | 'Sprint'
  | 'Jump'
  | 'AttackLight'
  | 'AttackHeavy'
  | 'Block'
  | 'Dodge'
  | 'Hit'
  | 'Interact'
  | 'Victory'
  | 'Defeat';

export interface AttackEvent {
  origin: THREE.Vector3;
  direction: THREE.Vector3;
  damage: number;
  range: number;
  heavy: boolean;
}

export class PlayerController {
  public root = new THREE.Group();
  public position = new THREE.Vector3(-1.2, 0, 12.0);
  public facingYaw = Math.PI;
  public hp = 120;
  public maxHp = 120;
  public stamina = 100;
  public maxStamina = 100;
  public isBlocking = false;
  public isDodging = false;
  public isDead = false;
  public equippedSwordId = 'espada_iniciacao';
  public attackDamageBonus = 0;

  private mixer!: THREE.AnimationMixer;
  private actions = new Map<string, THREE.AnimationAction>();
  private currentAnim: PlayerAnimState = 'Idle';
  private handRBone: THREE.Object3D | null = null;
  private handLBone: THREE.Object3D | null = null;
  private currentSwordMesh: THREE.Object3D | null = null;
  private currentShieldMesh: THREE.Object3D | null = null;

  private assetLoader: AssetLoader;
  private physics: PhysicsWorld;
  private events: EventBus;

  private attackTimer = 0;
  private attackHitTriggered = false;
  private currentAttackHeavy = false;
  private comboIndex = 0;
  private comboResetTimer = 0;
  private dodgeTimer = 0;
  private dodgeDir = new THREE.Vector3();
  private hitStunTimer = 0;
  private footstepTimer = 0;
  private onAttackHit?: (atk: AttackEvent) => void;

  constructor(assetLoader: AssetLoader, physics: PhysicsWorld, events: EventBus) {
    this.assetLoader = assetLoader;
    this.physics = physics;
    this.events = events;
    this.root.name = 'PlayerWarrior';
  }

  public setAttackCallback(cb: (atk: AttackEvent) => void): void {
    this.onAttackHit = cb;
  }

  private isMixamoRig = false;
  private hasIntegratedWeapons = false;
  private contactShadow: THREE.Mesh | null = null;
  private leftFootBone: THREE.Object3D | null = null;
  private rightFootBone: THREE.Object3D | null = null;
  private hipsBone: THREE.Object3D | null = null;
  private capeBones: THREE.Object3D[] = [];
  private capeTime = 0;

  public async init(initialSwordId: string): Promise<void> {
    const loaded = await this.assetLoader.load('/assets/characters/guerreiro_ordem.glb', true);
    this.root.add(loaded.scene);
    this.mixer = new THREE.AnimationMixer(loaded.scene);

    for (const clip of loaded.animations) {
      const action = this.mixer.clipAction(clip);
      const low = clip.name.toLowerCase();
      let mapped = clip.name;
      if (low.includes('idle')) mapped = 'Idle';
      else if (low.includes('walk')) mapped = 'Walk';
      else if (low.includes('sprint')) mapped = 'Sprint';
      else if (low.includes('run')) mapped = 'Run';
      else if (low.includes('agree') || low.includes('interact')) mapped = 'Interact';
      else if (low.includes('sad') || low.includes('defeat')) mapped = 'Defeat';
      else if (low.includes('sneak') || low.includes('dodge')) mapped = 'Dodge';

      const isOneShot = [
        'Jump',
        'AttackLight',
        'AttackHeavy',
        'Dodge',
        'Hit',
        'Interact',
        'Victory',
        'Defeat',
      ].includes(mapped);
      if (isOneShot) {
        action.setLoop(THREE.LoopOnce, 1);
        action.clampWhenFinished = mapped === 'Defeat' || mapped === 'Victory';
      }
      this.actions.set(clip.name, action);
      if (!this.actions.has(mapped)) this.actions.set(mapped, action);
    }

    this.capeBones = [];
    loaded.scene.traverse((obj) => {
      const clean = obj.name.replace(/[:_\s]/g, '').toLowerCase();
      if (clean.includes('ordemcrimsoncloak') || clean.includes('guerreiroordem')) {
        this.hasIntegratedWeapons = true;
      }
      if (obj instanceof THREE.Mesh && !clean.includes('ordemcrimsoncloak')) {
        const wearTex = new THREE.TextureLoader().load('/assets/textures/armor_wear_rough.png');
        wearTex.wrapS = wearTex.wrapT = THREE.RepeatWrapping;
        wearTex.repeat.set(3, 3);
        const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
        for (const m of mats) {
          if (m instanceof THREE.MeshStandardMaterial) {
            m.color.setHex(0x525864); // Weathered dark blackened-steel armor
            m.metalness = 0.76;
            m.roughness = 0.58;
            m.roughnessMap = wearTex;
            m.envMapIntensity = 0.85;
            m.needsUpdate = true;
          }
        }
      }
      if (clean === 'mixamorigrighthand' || clean === 'handr') {
        this.handRBone = obj;
        if (clean.startsWith('mixamorig')) this.isMixamoRig = true;
      }
      if (clean === 'mixamorigleftforearm' || clean === 'handl') {
        this.handLBone = obj;
      }
      if (clean === 'mixamorigleftfoot' || clean === 'footl') this.leftFootBone = obj;
      if (clean === 'mixamorigrightfoot' || clean === 'footr') this.rightFootBone = obj;
      if (clean === 'mixamorighips' || clean === 'hips') this.hipsBone = obj;
      if (clean === 'cape01' || clean === 'cape02' || clean === 'cape03') {
        this.capeBones.push(obj);
      }
    });
    this.capeBones.sort((a, b) => a.name.localeCompare(b.name));

    // Soft grounded contact shadow decal beneath warrior's feet
    const c = document.createElement('canvas');
    c.width = 128;
    c.height = 128;
    const ctx = c.getContext('2d')!;
    const g = ctx.createRadialGradient(64, 64, 8, 64, 64, 60);
    g.addColorStop(0, 'rgba(8, 10, 14, 0.72)');
    g.addColorStop(0.55, 'rgba(8, 10, 14, 0.30)');
    g.addColorStop(1, 'rgba(8, 10, 14, 0)');
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, 128, 128);
    this.contactShadow = new THREE.Mesh(
      new THREE.PlaneGeometry(1.38, 1.38),
      new THREE.MeshBasicMaterial({
        map: new THREE.CanvasTexture(c),
        transparent: true,
        depthWrite: false,
      }),
    );
    this.contactShadow.rotation.x = -Math.PI / 2;
    this.contactShadow.position.y = 0.022;
    this.root.add(this.contactShadow);

    await this.equipSword(initialSwordId);
    await this.equipShield('escudo_iniciacao');

    this.playAnim('Idle', 0.01);
    this.mixer.update(0.1);
    this.physics.teleportPlayer(this.position);
    this.root.position.copy(this.position);
    this.root.rotation.y = this.facingYaw;
  }

  public async equipSword(swordId: string): Promise<void> {
    this.equippedSwordId = swordId;
    if (this.currentSwordMesh && this.currentSwordMesh.parent) {
      this.currentSwordMesh.parent.remove(this.currentSwordMesh);
      this.currentSwordMesh = null;
    }
    // When the sculpted knight already has an integrated sword bound to Hand_R,
    // attach a calibrated Hand IK grip anchor (offset < 1 cm) and optional turquoise aura on upgrade.
    if (this.hasIntegratedWeapons || !this.handRBone) {
      const anchor = new THREE.Group();
      anchor.name = 'CalibratedSwordGrip';
      if (swordId === 'espada_conhecimento') {
        const aura = new THREE.PointLight(0x06b2b2, 2.4, 3.6);
        aura.position.set(0, 0.1, 0);
        anchor.add(aura);
      }
      (this.handRBone ?? this.root).add(anchor);
      this.currentSwordMesh = anchor;
      return;
    }
    const url =
      swordId === 'espada_conhecimento'
        ? '/assets/weapons/espada_conhecimento.glb'
        : '/assets/weapons/espada_iniciacao.glb';
    const loaded = await this.assetLoader.load(url, false);
    const sword = loaded.scene;
    if (this.isMixamoRig) {
      sword.scale.setScalar(100);
      sword.position.set(0.0, 1.1, 0.4);
      sword.rotation.set(Math.PI * 0.5, 0, Math.PI * 0.5);
    } else {
      sword.position.set(0, 0.012, 0.005);
      sword.rotation.set(Math.PI * 0.48, 0, 0);
    }
    this.handRBone.add(sword);
    this.currentSwordMesh = sword;
  }

  public async equipShield(shieldId: string): Promise<void> {
    if (this.currentShieldMesh && this.currentShieldMesh.parent) {
      this.currentShieldMesh.parent.remove(this.currentShieldMesh);
      this.currentShieldMesh = null;
    }
    if (this.hasIntegratedWeapons || !this.handLBone) return;
    const loaded = await this.assetLoader.load(`/assets/weapons/${shieldId}.glb`, false);
    const shield = loaded.scene;
    if (this.isMixamoRig) {
      shield.scale.setScalar(100);
      shield.position.set(0, 10, 6);
      shield.rotation.set(Math.PI * 0.5, Math.PI * 0.5, 0);
    } else {
      shield.position.set(-0.06, 0.04, 0.08);
      shield.rotation.set(0, -Math.PI * 0.42, 0);
    }
    this.handLBone.add(shield);
    this.currentShieldMesh = shield;
  }

  public playAnim(name: PlayerAnimState, fadeSeconds = 0.16, timeScale = 1.0): void {
    const next = this.actions.get(name);
    if (!next) return;
    if (this.currentAnim === name && next.isRunning()) {
      next.timeScale = timeScale;
      return;
    }
    const prev = this.actions.get(this.currentAnim);
    next.reset();
    next.timeScale = timeScale;
    next.play();
    if (prev && prev !== next) {
      prev.crossFadeTo(next, fadeSeconds, false);
    }
    this.currentAnim = name;
  }

  public takeDamage(amount: number): void {
    if (this.isDead || this.isDodging) return;
    let finalDmg = amount;
    if (this.isBlocking && this.stamina >= 12) {
      finalDmg = Math.round(amount * 0.22);
      this.stamina = Math.max(0, this.stamina - 16);
      this.events.emit('audio:sfx', { name: 'shield_block', intensity: 1.0 });
      this.events.emit('combat:hit', {
        position: { x: this.position.x, y: this.position.y + 1.2, z: this.position.z },
        heavy: false,
        blocked: true,
      });
    } else {
      this.hitStunTimer = 0.28;
      this.playAnim('Hit', 0.08);
      this.events.emit('audio:sfx', { name: 'sword_hit', intensity: 0.9 });
    }
    this.hp = Math.max(0, this.hp - finalDmg);
    this.events.emit('player:damaged', { amount: finalDmg, hp: this.hp, maxHp: this.maxHp });
    if (this.hp <= 0) {
      this.isDead = true;
      this.playAnim('Defeat', 0.15);
    }
  }

  public healFull(): void {
    this.hp = this.maxHp;
    this.stamina = this.maxStamina;
    this.isDead = false;
    this.playAnim('Idle', 0.15);
    this.events.emit('player:healed', { amount: this.maxHp, hp: this.hp, maxHp: this.maxHp });
  }

  public teleport(pos: THREE.Vector3, yaw?: number): void {
    this.position.copy(pos);
    this.physics.teleportPlayer(pos);
    this.root.position.copy(pos);
    if (yaw !== undefined) {
      this.facingYaw = yaw;
      this.root.rotation.y = yaw;
    }
  }

  public update(
    dt: number,
    input: InputManager,
    cameraCtrl: ThirdPersonCamera,
    allowControl: boolean,
  ): void {
    if (this.mixer) this.mixer.update(dt);
    if (this.isDead) return;

    // Combo decay timer
    if (this.comboResetTimer > 0) {
      this.comboResetTimer -= dt;
      if (this.comboResetTimer <= 0) this.comboIndex = 0;
    }

    if (!allowControl) {
      this.isBlocking = false;
      return;
    }

    if (this.hitStunTimer > 0) {
      this.hitStunTimer -= dt;
      return;
    }

    // Dodge roll active
    if (this.dodgeTimer > 0) {
      this.dodgeTimer -= dt;
      this.isDodging = this.dodgeTimer > 0.08;
      const move = this.dodgeDir.clone().multiplyScalar(8.8 * dt);
      this.position.copy(this.physics.movePlayer(move, dt));
      this.root.position.copy(this.position);
      return;
    }
    this.isDodging = false;

    // Attack active window
    if (this.attackTimer > 0) {
      this.attackTimer -= dt;
      const hitPoint = this.currentAttackHeavy ? 0.36 : 0.22;
      if (!this.attackHitTriggered && this.attackTimer <= hitPoint) {
        this.attackHitTriggered = true;
        const baseDmg = this.equippedSwordId === 'espada_conhecimento' ? 36 : 22;
        const dmg = Math.round(
          (baseDmg + this.attackDamageBonus) * (this.currentAttackHeavy ? 1.55 : 1 + this.comboIndex * 0.15),
        );
        const dir = new THREE.Vector3(Math.sin(this.facingYaw), 0, Math.cos(this.facingYaw));
        this.onAttackHit?.({
          origin: this.position.clone().add(new THREE.Vector3(0, 1.1, 0)),
          direction: dir,
          damage: dmg,
          range: this.currentAttackHeavy ? 2.85 : 2.45,
          heavy: this.currentAttackHeavy,
        });
      }
      // Subtle forward lunge during strike
      const lunge = new THREE.Vector3(Math.sin(this.facingYaw), 0, Math.cos(this.facingYaw)).multiplyScalar(1.4 * dt);
      this.position.copy(this.physics.movePlayer(lunge, dt));
      this.root.position.copy(this.position);
      return;
    }

    // Shield block (RMB)
    this.isBlocking = input.isMouseDown(2) && this.stamina > 5;

    // Trigger Light Attack (LMB) or Heavy Attack (Q)
    if (input.wasMousePressed(0) && !this.isBlocking && this.stamina >= 14) {
      this.startAttack(false);
      return;
    }
    if (input.wasActionPressed('heavyAttack') && !this.isBlocking && this.stamina >= 26) {
      this.startAttack(true);
      return;
    }

    // Movement vector relative to camera
    const fwd = cameraCtrl.getForwardXZ();
    const right = cameraCtrl.getRightXZ();
    const moveDir = new THREE.Vector3();
    if (input.isActionDown('forward')) moveDir.add(fwd);
    if (input.isActionDown('backward')) moveDir.sub(fwd);
    if (input.isActionDown('right')) moveDir.add(right);
    if (input.isActionDown('left')) moveDir.sub(right);

    const hasMove = moveDir.lengthSq() > 0.001;
    if (hasMove) moveDir.normalize();

    // Dodge (Alt)
    if (input.wasActionPressed('dodge') && this.stamina >= 22) {
      this.stamina = Math.max(0, this.stamina - 22);
      this.dodgeTimer = 0.42;
      this.isDodging = true;
      this.dodgeDir.copy(hasMove ? moveDir : new THREE.Vector3(Math.sin(this.facingYaw), 0, Math.cos(this.facingYaw)));
      this.facingYaw = Math.atan2(this.dodgeDir.x, this.dodgeDir.z);
      this.root.rotation.y = this.facingYaw;
      this.playAnim('Dodge', 0.08, 1.3);
      return;
    }

    // Jump (Space)
    if (input.wasActionPressed('jump') && this.physics.isGrounded) {
      if (this.physics.jump(7.2)) {
        this.playAnim('Jump', 0.08, 1.15);
      }
    }

    // Speed & Stamina management
    const sprinting = hasMove && input.isActionDown('sprint') && !this.isBlocking && this.stamina > 8;
    const speed = this.isBlocking ? 2.4 : sprinting ? 7.4 : 4.8;
    if (sprinting) {
      this.stamina = Math.max(0, this.stamina - 18 * dt);
    } else {
      const regen = this.isBlocking ? 7 : 22;
      this.stamina = Math.min(this.maxStamina, this.stamina + regen * dt);
    }
    this.events.emit('player:stamina', { stamina: this.stamina, maxStamina: this.maxStamina });

    const deltaMove = moveDir.clone().multiplyScalar(speed * dt);
    const prevPos = this.position.clone();
    this.position.copy(this.physics.movePlayer(deltaMove, dt));
    this.root.position.copy(this.position);

    const actualSpeed = this.position.distanceTo(prevPos) / Math.max(dt, 0.001);

    // Smooth character rotation toward movement direction
    if (hasMove) {
      const targetYaw = Math.atan2(moveDir.x, moveDir.z);
      let diff = targetYaw - this.facingYaw;
      while (diff > Math.PI) diff -= Math.PI * 2;
      while (diff < -Math.PI) diff += Math.PI * 2;
      this.facingYaw += diff * Math.min(1, dt * 11);
      this.root.rotation.y = this.facingYaw;

      // Footsteps audio synchronized to stride
      if (this.physics.isGrounded) {
        this.footstepTimer -= dt;
        if (this.footstepTimer <= 0) {
          this.footstepTimer = sprinting ? 0.30 : 0.44;
          this.events.emit('audio:sfx', { name: 'footstep', intensity: sprinting ? 0.9 : 0.6 });
        }
      }
    }

    // Locomotion animation with foot-sliding prevention (timeScale matched to real velocity)
    if (!this.physics.isGrounded) {
      this.playAnim('Jump', 0.12);
    } else if (this.isBlocking) {
      this.playAnim('Block', 0.12);
    } else if (actualSpeed > 5.8) {
      this.playAnim('Sprint', 0.14, THREE.MathUtils.clamp(actualSpeed / 6.8, 0.85, 1.35));
    } else if (actualSpeed > 2.2) {
      this.playAnim('Run', 0.14, THREE.MathUtils.clamp(actualSpeed / 4.6, 0.8, 1.25));
    } else if (actualSpeed > 0.35) {
      this.playAnim('Walk', 0.14, THREE.MathUtils.clamp(actualSpeed / 2.2, 0.7, 1.2));
    } else {
      this.playAnim('Idle', 0.18);
    }

    this.applySecondaryCapeAndFootIK(dt, actualSpeed);
  }

  private applySecondaryCapeAndFootIK(dt: number, moveSpeed: number): void {
    this.capeTime += dt;
    // Secondary cape cloth dynamics layered cleanly over skeletal animation
    const wind = Math.sin(this.capeTime * 2.4) * 0.05 + Math.sin(this.capeTime * 5.1) * 0.02;
    const speedBillow = THREE.MathUtils.clamp(moveSpeed * 0.045, 0, 0.36);
    this.capeBones.forEach((b, idx) => {
      const weight = 0.55 + idx * 0.35;
      b.rotation.x += (speedBillow + wind) * weight * 0.35;
      b.rotation.z += Math.cos(this.capeTime * 1.9 + idx * 0.9) * 0.03 * weight;
    });

    // Active Foot IK ground-clamping: keep feet from sinking below cobblestone surface (y=0)
    if (this.physics.isGrounded && this.leftFootBone && this.rightFootBone && this.hipsBone) {
      const wl = new THREE.Vector3();
      const wr = new THREE.Vector3();
      this.leftFootBone.getWorldPosition(wl);
      this.rightFootBone.getWorldPosition(wr);
      const minFootY = Math.min(wl.y, wr.y);
      if (minFootY < 0.01) {
        this.hipsBone.position.y += (0.01 - minFootY) * 0.5;
      }
    }
  }

  public getBiomechanicsMetrics(): {
    handGripOffsetCm: number;
    leftFootY: number;
    rightFootY: number;
    capeBonesCount: number;
    boneCount: number;
  } {
    this.root.updateMatrixWorld(true);
    let handGripOffsetCm = 0;
    if (this.handRBone && this.currentSwordMesh) {
      const hw = new THREE.Vector3();
      const sw = new THREE.Vector3();
      this.handRBone.getWorldPosition(hw);
      this.currentSwordMesh.getWorldPosition(sw);
      handGripOffsetCm = Number((hw.distanceTo(sw) * 100).toFixed(2));
    }
    const wl = new THREE.Vector3();
    const wr = new THREE.Vector3();
    if (this.leftFootBone) this.leftFootBone.getWorldPosition(wl);
    if (this.rightFootBone) this.rightFootBone.getWorldPosition(wr);
    let boneCount = 0;
    this.root.traverse((o) => {
      if ((o as THREE.Bone).isBone) boneCount += 1;
    });
    return {
      handGripOffsetCm,
      leftFootY: Number(wl.y.toFixed(3)),
      rightFootY: Number(wr.y.toFixed(3)),
      capeBonesCount: this.capeBones.length,
      boneCount,
    };
  }

  private startAttack(heavy: boolean): void {
    this.stamina = Math.max(0, this.stamina - (heavy ? 26 : 14));
    this.currentAttackHeavy = heavy;
    this.attackTimer = heavy ? 0.68 : 0.44;
    this.attackHitTriggered = false;
    this.comboIndex = heavy ? 0 : (this.comboIndex + 1) % 3;
    this.comboResetTimer = 1.4;
    this.playAnim(heavy ? 'AttackHeavy' : 'AttackLight', 0.06, heavy ? 1.0 : 1.25);
    this.events.emit('audio:sfx', { name: 'sword_swing', intensity: heavy ? 1.0 : 0.75 });
  }
}
