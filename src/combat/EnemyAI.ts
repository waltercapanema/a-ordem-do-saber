import * as THREE from 'three';
import { AssetLoader } from '@/characters/AssetLoader';
import { EventBus } from '@/core/EventBus';

export type EnemyState = 'PATROL' | 'ALERT' | 'CHASE' | 'ATTACK' | 'DEFEND' | 'RECOVER' | 'DEAD';

export interface EnemyConfig {
  id: string;
  name: string;
  archetype: 'aggressive' | 'defensive';
  spawn: THREE.Vector3;
  patrolPoints: THREE.Vector3[];
  maxHp: number;
  damage: number;
  xpReward: number;
}

export class EnemyAI {
  public readonly id: string;
  public readonly name: string;
  public readonly archetype: 'aggressive' | 'defensive';
  public readonly xpReward: number;
  public root = new THREE.Group();
  public position = new THREE.Vector3();
  public hp: number;
  public maxHp: number;
  public state: EnemyState = 'PATROL';

  private config: EnemyConfig;
  private mixer!: THREE.AnimationMixer;
  private actions = new Map<string, THREE.AnimationAction>();
  private currentAnim = 'Idle';
  private patrolIndex = 0;
  private stateTimer = 0;
  private attackHitDone = false;
  private facingYaw = 0;
  private events: EventBus;
  private onStrikePlayer: (damage: number) => void;

  constructor(
    config: EnemyConfig,
    events: EventBus,
    onStrikePlayer: (damage: number) => void,
  ) {
    this.config = config;
    this.id = config.id;
    this.name = config.name;
    this.archetype = config.archetype;
    this.xpReward = config.xpReward;
    this.maxHp = config.maxHp;
    this.hp = config.maxHp;
    this.position.copy(config.spawn);
    this.events = events;
    this.onStrikePlayer = onStrikePlayer;
  }

  public async init(scene: THREE.Scene, assetLoader: AssetLoader): Promise<void> {
    const [loaded, sword] = await Promise.all([
      assetLoader.load('/assets/characters/sentinela_inimigo.glb', true),
      assetLoader.load('/assets/weapons/espada_iniciacao.glb', false),
    ]);

    this.root.add(loaded.scene);
    this.root.position.copy(this.position);
    this.mixer = new THREE.AnimationMixer(loaded.scene);
    for (const clip of loaded.animations) {
      const a = this.mixer.clipAction(clip);
      const low = clip.name.toLowerCase();
      let mapped = clip.name;
      if (low.includes('idle')) mapped = 'Idle';
      else if (low.includes('walk')) mapped = 'Walk';
      else if (low.includes('run')) mapped = 'Run';
      else if (low.includes('sad') || low.includes('defeat')) mapped = 'Defeat';
      if (['AttackLight', 'AttackHeavy', 'Hit', 'Defeat'].includes(mapped)) {
        a.setLoop(THREE.LoopOnce, 1);
        a.clampWhenFinished = mapped === 'Defeat';
      }
      this.actions.set(clip.name, a);
      if (!this.actions.has(mapped)) this.actions.set(mapped, a);
    }

    let handR: THREE.Object3D | null = null;
    let isMixamo = false;
    let hasIntegratedSword = false;
    loaded.scene.traverse((o) => {
      const clean = o.name.replace(/[:_\s]/g, '').toLowerCase();
      if (clean.includes('sentinelainimigo')) hasIntegratedSword = true;
      if (clean === 'mixamorigrighthand' || clean === 'handr') {
        handR = o;
        if (clean.startsWith('mixamorig')) isMixamo = true;
      }
    });
    if (handR && !hasIntegratedSword) {
      if (isMixamo) {
        sword.scene.scale.setScalar(100);
        sword.scene.position.set(0, 1.1, 0.4);
        sword.scene.rotation.set(Math.PI * 0.5, 0, Math.PI * 0.5);
      } else {
        sword.scene.position.set(0, 0.012, 0.005);
        sword.scene.rotation.set(Math.PI * 0.48, 0, 0);
      }
      (handR as THREE.Object3D).add(sword.scene);
    }

    // Grounded contact shadow beneath enemy
    const shadow = new THREE.Mesh(
      new THREE.CircleGeometry(0.62, 16),
      new THREE.MeshBasicMaterial({ color: 0x080a0e, transparent: true, opacity: 0.36, depthWrite: false }),
    );
    shadow.rotation.x = -Math.PI / 2;
    shadow.position.y = 0.016;
    this.root.add(shadow);

    this.playAnim('Idle', 0.01);
    this.mixer.update(0.1);
    scene.add(this.root);
  }

  private playAnim(name: string, fade = 0.16): void {
    const next = this.actions.get(name);
    if (!next) return;
    if (this.currentAnim === name && next.isRunning()) return;
    const prev = this.actions.get(this.currentAnim);
    next.reset().play();
    if (prev && prev !== next) prev.crossFadeTo(next, fade, false);
    this.currentAnim = name;
  }

  public takeDamage(amount: number, heavy: boolean): { actualDamage: number; blocked: boolean } {
    if (this.state === 'DEAD') return { actualDamage: 0, blocked: false };

    let blocked = false;
    let finalDmg = amount;
    if (this.state === 'DEFEND' && !heavy) {
      blocked = true;
      finalDmg = Math.max(3, Math.round(amount * 0.25));
    }

    this.hp = Math.max(0, this.hp - finalDmg);
    this.events.emit('enemy:damaged', {
      enemyId: this.id,
      name: this.name,
      amount: finalDmg,
      hp: this.hp,
      maxHp: this.maxHp,
    });

    if (this.hp <= 0) {
      this.state = 'DEAD';
      this.playAnim('Defeat', 0.12);
      this.events.emit('enemy:defeated', {
        enemyId: this.id,
        name: this.name,
        xpReward: this.xpReward,
      });
    } else if (!blocked) {
      this.state = 'RECOVER';
      this.stateTimer = 0.42;
      this.playAnim('Hit', 0.08);
    }

    return { actualDamage: finalDmg, blocked };
  }

  public update(dt: number, playerPos: THREE.Vector3, playerAlive: boolean): void {
    if (this.mixer) this.mixer.update(dt);
    if (this.state === 'DEAD') return;

    const toPlayer = playerPos.clone().sub(this.position);
    toPlayer.y = 0;
    const dist = toPlayer.length();
    const detectRange = 11.5;
    const attackRange = 2.25;
    const leashRange = 20.0;

    if (!playerAlive) {
      this.state = 'PATROL';
    }

    switch (this.state) {
      case 'PATROL': {
        if (playerAlive && dist < detectRange) {
          this.state = 'ALERT';
          this.stateTimer = 0.45;
          this.playAnim('Idle', 0.12);
          break;
        }
        const wp = this.config.patrolPoints[this.patrolIndex];
        const toWp = wp.clone().sub(this.position);
        toWp.y = 0;
        if (toWp.length() < 0.45) {
          this.patrolIndex = (this.patrolIndex + 1) % this.config.patrolPoints.length;
        } else {
          toWp.normalize();
          this.position.addScaledVector(toWp, 1.9 * dt);
          this.turnToward(toWp, dt);
          this.playAnim('Walk', 0.18);
        }
        break;
      }

      case 'ALERT': {
        this.turnToward(toPlayer.normalize(), dt * 1.4);
        this.stateTimer -= dt;
        if (this.stateTimer <= 0) {
          this.state = 'CHASE';
        }
        break;
      }

      case 'CHASE': {
        if (dist > leashRange) {
          this.state = 'PATROL';
          break;
        }
        if (dist <= attackRange) {
          if (this.archetype === 'defensive' && Math.random() < 0.35) {
            this.state = 'DEFEND';
            this.stateTimer = 1.1;
            this.playAnim('Block', 0.12);
          } else {
            this.state = 'ATTACK';
            this.stateTimer = 0.85;
            this.attackHitDone = false;
            this.playAnim(this.archetype === 'aggressive' ? 'AttackHeavy' : 'AttackLight', 0.1);
            this.events.emit('audio:sfx', { name: 'sword_swing', intensity: 0.7 });
          }
          break;
        }
        toPlayer.normalize();
        const chaseSpeed = this.archetype === 'aggressive' ? 3.9 : 3.2;
        this.position.addScaledVector(toPlayer, chaseSpeed * dt);
        this.turnToward(toPlayer, dt);
        this.playAnim('Run', 0.15);
        break;
      }

      case 'ATTACK': {
        this.turnToward(toPlayer.normalize(), dt * 0.6);
        this.stateTimer -= dt;
        if (!this.attackHitDone && this.stateTimer <= 0.42) {
          this.attackHitDone = true;
          if (dist <= attackRange + 0.65 && playerAlive) {
            this.onStrikePlayer(this.config.damage);
          }
        }
        if (this.stateTimer <= 0) {
          this.state = 'RECOVER';
          this.stateTimer = this.archetype === 'aggressive' ? 0.55 : 0.75;
          this.playAnim('Idle', 0.15);
        }
        break;
      }

      case 'DEFEND': {
        this.turnToward(toPlayer.normalize(), dt);
        this.stateTimer -= dt;
        if (this.stateTimer <= 0) {
          this.state = dist <= attackRange + 0.5 ? 'ATTACK' : 'CHASE';
          this.stateTimer = 0.85;
          this.attackHitDone = false;
          if (this.state === 'ATTACK') this.playAnim('AttackLight', 0.1);
        }
        break;
      }

      case 'RECOVER': {
        this.stateTimer -= dt;
        if (this.stateTimer <= 0) {
          this.state = dist < detectRange ? 'CHASE' : 'PATROL';
        }
        break;
      }
    }

    this.root.position.copy(this.position);
    this.root.rotation.y = this.facingYaw;
  }

  private turnToward(dir: THREE.Vector3, dt: number): void {
    const targetYaw = Math.atan2(dir.x, dir.z);
    let diff = targetYaw - this.facingYaw;
    while (diff > Math.PI) diff -= Math.PI * 2;
    while (diff < -Math.PI) diff += Math.PI * 2;
    this.facingYaw += diff * Math.min(1, dt * 8);
  }
}
