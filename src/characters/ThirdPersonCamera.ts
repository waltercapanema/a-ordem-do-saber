import * as THREE from 'three';
import { InputManager } from '@/core/InputManager';
import { PhysicsWorld } from '@/physics/PhysicsWorld';

export type CameraPreset = 'EXPLORATION' | 'DIALOGUE' | 'REWARD';

export class ThirdPersonCamera {
  public yaw = Math.PI; // Facing -Z (down the village street toward tavern & gate)
  public pitch = 0.24;
  public desiredDistance = 5.2;
  private currentDistance = 5.2;
  private currentPos = new THREE.Vector3(0, 4, 27);
  private currentLookAt = new THREE.Vector3(0, 1.5, 22);
  private preset: CameraPreset = 'EXPLORATION';
  private shakeIntensity = 0;
  private rewardOrbitAngle = 0;
  private dialogueTargetPos = new THREE.Vector3();
  private dialogueCamPos = new THREE.Vector3();

  private camera: THREE.PerspectiveCamera;
  private physics: PhysicsWorld;

  constructor(camera: THREE.PerspectiveCamera, physics: PhysicsWorld) {
    this.camera = camera;
    this.physics = physics;
  }

  public setPreset(
    preset: CameraPreset,
    camPos?: THREE.Vector3,
    lookPos?: THREE.Vector3,
    snap = true,
  ): void {
    this.preset = preset;
    if (camPos) this.dialogueCamPos.copy(camPos);
    if (lookPos) this.dialogueTargetPos.copy(lookPos);
    if (preset === 'DIALOGUE' && snap && camPos && lookPos) {
      this.currentPos.copy(camPos);
      this.currentLookAt.copy(lookPos);
      this.camera.position.copy(camPos);
      this.camera.lookAt(lookPos);
    }
    if (preset === 'REWARD') this.rewardOrbitAngle = 0;
  }

  public addShake(amount: number): void {
    this.shakeIntensity = Math.min(0.45, this.shakeIntensity + amount);
  }

  public update(
    dt: number,
    playerPos: THREE.Vector3,
    input: InputManager,
    lockedTargetPos: THREE.Vector3 | null,
  ): void {
    const smooth = 1 - Math.exp(-10 * dt);

    if (this.preset === 'DIALOGUE') {
      this.currentPos.lerp(this.dialogueCamPos, smooth);
      this.currentLookAt.lerp(this.dialogueTargetPos, smooth);
      this.camera.position.copy(this.currentPos);
      this.camera.lookAt(this.currentLookAt);
      return;
    }

    if (this.preset === 'REWARD') {
      this.rewardOrbitAngle += dt * 0.75;
      const desired = new THREE.Vector3(
        playerPos.x + Math.sin(this.rewardOrbitAngle) * 3.1,
        playerPos.y + 1.85,
        playerPos.z + Math.cos(this.rewardOrbitAngle) * 3.1,
      );
      const look = new THREE.Vector3(playerPos.x, playerPos.y + 1.25, playerPos.z);
      this.currentPos.lerp(desired, smooth);
      this.currentLookAt.lerp(look, smooth);
      this.camera.position.copy(this.currentPos);
      this.camera.lookAt(this.currentLookAt);
      return;
    }

    // Free mouse orbit + wheel zoom
    const { dx, dy } = input.consumeMouseDelta();
    const wheel = input.consumeWheelDelta();
    if (wheel !== 0) {
      this.desiredDistance = THREE.MathUtils.clamp(this.desiredDistance + wheel * 0.45, 2.8, 8.2);
    }

    if (lockedTargetPos) {
      const toEnemy = lockedTargetPos.clone().sub(playerPos);
      const targetYaw = Math.atan2(toEnemy.x, toEnemy.z);
      let diff = targetYaw - this.yaw;
      while (diff > Math.PI) diff -= Math.PI * 2;
      while (diff < -Math.PI) diff += Math.PI * 2;
      this.yaw += diff * Math.min(1, dt * 7.5);
      this.pitch = THREE.MathUtils.lerp(this.pitch, 0.22, dt * 4);
    } else {
      this.yaw -= dx * input.mouseSensitivity;
      this.pitch = THREE.MathUtils.clamp(
        this.pitch + dy * input.mouseSensitivity,
        -0.22,
        1.02,
      );
    }

    const pivot = new THREE.Vector3(playerPos.x, playerPos.y + 1.58, playerPos.z);
    const horizDist = Math.cos(this.pitch) * this.desiredDistance;
    const vertOffset = Math.sin(this.pitch) * this.desiredDistance;

    // Slight over-the-shoulder offset for cinematic RPG framing
    const rightX = Math.cos(this.yaw);
    const rightZ = -Math.sin(this.yaw);

    const idealCamPos = new THREE.Vector3(
      pivot.x - Math.sin(this.yaw) * horizDist + rightX * 0.32,
      pivot.y + vertOffset,
      pivot.z - Math.cos(this.yaw) * horizDist + rightZ * 0.32,
    );

    // Wall collision raycast
    const safeDist = this.physics.raycastCamera(pivot, idealCamPos, this.desiredDistance);
    this.currentDistance = THREE.MathUtils.lerp(this.currentDistance, safeDist, 1 - Math.exp(-14 * dt));

    const dir = idealCamPos.clone().sub(pivot).normalize();
    const finalPos = pivot.clone().addScaledVector(dir, this.currentDistance);
    finalPos.y = Math.max(0.55, finalPos.y);

    if (this.shakeIntensity > 0.002) {
      finalPos.x += (Math.random() - 0.5) * this.shakeIntensity;
      finalPos.y += (Math.random() - 0.5) * this.shakeIntensity;
      this.shakeIntensity *= Math.exp(-12 * dt);
    } else {
      this.shakeIntensity = 0;
    }

    const lookTarget = lockedTargetPos
      ? pivot.clone().lerp(new THREE.Vector3(lockedTargetPos.x, lockedTargetPos.y + 1.2, lockedTargetPos.z), 0.35)
      : new THREE.Vector3(
          pivot.x + Math.sin(this.yaw) * 2.4,
          pivot.y - 0.15,
          pivot.z + Math.cos(this.yaw) * 2.4,
        );

    this.currentPos.lerp(finalPos, smooth);
    this.currentLookAt.lerp(lookTarget, smooth);

    this.camera.position.copy(this.currentPos);
    this.camera.lookAt(this.currentLookAt);
  }

  public getForwardXZ(): THREE.Vector3 {
    return new THREE.Vector3(Math.sin(this.yaw), 0, Math.cos(this.yaw)).normalize();
  }

  public getRightXZ(): THREE.Vector3 {
    return new THREE.Vector3(-Math.cos(this.yaw), 0, Math.sin(this.yaw)).normalize();
  }
}
