import * as THREE from 'three';
import { EnemyAI } from './EnemyAI';
import { AttackEvent } from '@/characters/PlayerController';
import { EventBus } from '@/core/EventBus';

interface SparkBurst {
  points: THREE.Points;
  velocities: THREE.Vector3[];
  life: number;
}

export class CombatSystem {
  public enemies: EnemyAI[] = [];
  public lockedEnemy: EnemyAI | null = null;
  private sparks: SparkBurst[] = [];
  private scene: THREE.Scene;
  private events: EventBus;

  constructor(scene: THREE.Scene, events: EventBus) {
    this.scene = scene;
    this.events = events;

    this.events.on('combat:hit', ({ position, heavy, blocked }) => {
      this.spawnSparks(
        new THREE.Vector3(position.x, position.y, position.z),
        blocked ? 0x06b2b2 : heavy ? 0xffaa33 : 0xffe0a0,
      );
    });
  }

  public addEnemy(enemy: EnemyAI): void {
    this.enemies.push(enemy);
  }

  public toggleLockOn(playerPos: THREE.Vector3): EnemyAI | null {
    if (this.lockedEnemy && this.lockedEnemy.state !== 'DEAD') {
      this.lockedEnemy = null;
      return null;
    }
    let nearest: EnemyAI | null = null;
    let bestDist = 16;
    for (const e of this.enemies) {
      if (e.state === 'DEAD') continue;
      const d = e.position.distanceTo(playerPos);
      if (d < bestDist) {
        bestDist = d;
        nearest = e;
      }
    }
    this.lockedEnemy = nearest;
    return nearest;
  }

  public resolvePlayerAttack(atk: AttackEvent): boolean {
    let hitAny = false;
    for (const enemy of this.enemies) {
      if (enemy.state === 'DEAD') continue;
      const toEnemy = enemy.position.clone().sub(atk.origin);
      toEnemy.y = 0;
      const dist = toEnemy.length();
      if (dist > atk.range) continue;

      const dirNorm = toEnemy.normalize();
      const dot = dirNorm.dot(atk.direction);
      if (dot < 0.25) continue; // Front arc ~150 degrees

      const res = enemy.takeDamage(atk.damage, atk.heavy);
      hitAny = true;
      this.events.emit('audio:sfx', {
        name: res.blocked ? 'shield_block' : 'sword_hit',
        intensity: atk.heavy ? 1.0 : 0.8,
      });
      this.events.emit('combat:hit', {
        position: { x: enemy.position.x, y: enemy.position.y + 1.25, z: enemy.position.z },
        heavy: atk.heavy,
        blocked: res.blocked,
      });
    }
    return hitAny;
  }

  private spawnSparks(origin: THREE.Vector3, colorHex: number): void {
    const count = 18;
    const positions = new Float32Array(count * 3);
    const velocities: THREE.Vector3[] = [];
    for (let i = 0; i < count; i++) {
      positions[i * 3] = origin.x;
      positions[i * 3 + 1] = origin.y;
      positions[i * 3 + 2] = origin.z;
      velocities.push(
        new THREE.Vector3(
          (Math.random() - 0.5) * 5.2,
          1.2 + Math.random() * 3.8,
          (Math.random() - 0.5) * 5.2,
        ),
      );
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(positions, 3));
    const mat = new THREE.PointsMaterial({
      color: colorHex,
      size: 0.14,
      transparent: true,
      opacity: 1,
    });
    const points = new THREE.Points(geo, mat);
    this.scene.add(points);
    this.sparks.push({ points, velocities, life: 0.38 });
  }

  public update(dt: number, playerPos: THREE.Vector3, playerAlive: boolean, active: boolean): void {
    if (this.lockedEnemy && (this.lockedEnemy.state === 'DEAD' || this.lockedEnemy.position.distanceTo(playerPos) > 20)) {
      this.lockedEnemy = null;
    }

    if (active) {
      for (const enemy of this.enemies) {
        enemy.update(dt, playerPos, playerAlive);
      }
    }

    // Update impact spark particles
    for (let i = this.sparks.length - 1; i >= 0; i--) {
      const s = this.sparks[i];
      s.life -= dt;
      if (s.life <= 0) {
        this.scene.remove(s.points);
        s.points.geometry.dispose();
        (s.points.material as THREE.Material).dispose();
        this.sparks.splice(i, 1);
        continue;
      }
      const attr = s.points.geometry.getAttribute('position') as THREE.BufferAttribute;
      for (let j = 0; j < s.velocities.length; j++) {
        const v = s.velocities[j];
        v.y -= 11 * dt;
        attr.setXYZ(j, attr.getX(j) + v.x * dt, attr.getY(j) + v.y * dt, attr.getZ(j) + v.z * dt);
      }
      attr.needsUpdate = true;
      (s.points.material as THREE.PointsMaterial).opacity = s.life / 0.38;
    }
  }
}
