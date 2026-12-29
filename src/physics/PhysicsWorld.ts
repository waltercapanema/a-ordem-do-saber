import RAPIER from '@dimforge/rapier3d-compat';
import * as THREE from 'three';

export interface BoxColliderSpec {
  id?: string;
  x: number;
  y: number;
  z: number;
  hx: number;
  hy: number;
  hz: number;
}

export class PhysicsWorld {
  public world!: RAPIER.World;
  private controller!: RAPIER.KinematicCharacterController;
  private playerBody!: RAPIER.RigidBody;
  private playerCollider!: RAPIER.Collider;
  private namedColliders = new Map<string, RAPIER.Collider>();
  private verticalVelocity = 0;
  public isGrounded = true;

  public async init(): Promise<void> {
    await RAPIER.init();
    this.world = new RAPIER.World({ x: 0, y: -18.0, z: 0 });

    // Ground plane collider at y = 0
    const groundDesc = RAPIER.ColliderDesc.cuboid(120, 0.5, 120).setTranslation(0, -0.5, 0);
    this.world.createCollider(groundDesc);

    // Kinematic capsule for player character (radius 0.42, halfHeight 0.55 -> total 1.94m)
    const bodyDesc = RAPIER.RigidBodyDesc.kinematicPositionBased().setTranslation(0, 1.0, 22);
    this.playerBody = this.world.createRigidBody(bodyDesc);
    const colDesc = RAPIER.ColliderDesc.capsule(0.50, 0.42);
    this.playerCollider = this.world.createCollider(colDesc, this.playerBody);

    this.controller = this.world.createCharacterController(0.04);
    this.controller.enableAutostep(0.35, 0.25, true);
    this.controller.enableSnapToGround(0.25);
    this.controller.setApplyImpulsesToDynamicBodies(false);
  }

  public addStaticBox(spec: BoxColliderSpec): void {
    const desc = RAPIER.ColliderDesc.cuboid(spec.hx, spec.hy, spec.hz).setTranslation(
      spec.x,
      spec.y,
      spec.z,
    );
    const col = this.world.createCollider(desc);
    if (spec.id) {
      this.namedColliders.set(spec.id, col);
    }
  }

  public removeColliderById(id: string): void {
    const col = this.namedColliders.get(id);
    if (col) {
      this.world.removeCollider(col, true);
      this.namedColliders.delete(id);
    }
  }

  public teleportPlayer(pos: THREE.Vector3): void {
    this.playerBody.setNextKinematicTranslation({ x: pos.x, y: pos.y + 0.92, z: pos.z });
    this.world.step();
    this.verticalVelocity = 0;
  }

  public jump(impulse = 7.4): boolean {
    if (!this.isGrounded) return false;
    this.verticalVelocity = impulse;
    this.isGrounded = false;
    return true;
  }

  public movePlayer(desiredHoriz: THREE.Vector3, dt: number): THREE.Vector3 {
    const clampedDt = Math.min(dt, 0.05);
    this.verticalVelocity -= 21.0 * clampedDt;
    if (this.isGrounded && this.verticalVelocity < -0.5) {
      this.verticalVelocity = -0.5;
    }

    const desired = {
      x: desiredHoriz.x,
      y: this.verticalVelocity * clampedDt,
      z: desiredHoriz.z,
    };

    this.controller.computeColliderMovement(this.playerCollider, desired);
    const corrected = this.controller.computedMovement();
    const current = this.playerBody.translation();

    const nextX = current.x + corrected.x;
    const nextY = Math.max(0.92, current.y + corrected.y);
    const nextZ = current.z + corrected.z;

    this.playerBody.setNextKinematicTranslation({ x: nextX, y: nextY, z: nextZ });
    this.world.step();

    this.isGrounded = this.controller.computedGrounded() || nextY <= 0.94;
    if (this.isGrounded && this.verticalVelocity < 0) {
      this.verticalVelocity = 0;
    }

    return new THREE.Vector3(nextX, nextY - 0.92, nextZ);
  }

  public getPlayerPosition(): THREE.Vector3 {
    const t = this.playerBody.translation();
    return new THREE.Vector3(t.x, t.y - 0.92, t.z);
  }

  public raycastCamera(origin: THREE.Vector3, target: THREE.Vector3, maxDist: number): number {
    const dir = target.clone().sub(origin);
    const len = dir.length();
    if (len < 0.001) return maxDist;
    dir.normalize();
    const ray = new RAPIER.Ray(
      { x: origin.x, y: origin.y, z: origin.z },
      { x: dir.x, y: dir.y, z: dir.z },
    );
    const hit = this.world.castRay(
      ray,
      Math.min(maxDist, len),
      true,
      undefined,
      undefined,
      this.playerCollider,
    );
    if (hit && hit.timeOfImpact > 0.4) {
      return Math.max(1.1, hit.timeOfImpact - 0.25);
    }
    return maxDist;
  }
}
