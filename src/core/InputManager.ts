export interface KeyBindings {
  forward: string;
  backward: string;
  left: string;
  right: string;
  sprint: string;
  jump: string;
  dodge: string;
  interact: string;
  map: string;
  inventory: string;
  lockTarget: string;
  heavyAttack: string;
}

export const DEFAULT_KEY_BINDINGS: KeyBindings = {
  forward: 'KeyW',
  backward: 'KeyS',
  left: 'KeyA',
  right: 'KeyD',
  sprint: 'ShiftLeft',
  jump: 'Space',
  dodge: 'AltLeft',
  interact: 'KeyE',
  map: 'Tab',
  inventory: 'KeyI',
  lockTarget: 'KeyF',
  heavyAttack: 'KeyQ',
};

export class InputManager {
  public bindings: KeyBindings = { ...DEFAULT_KEY_BINDINGS };
  public mouseSensitivity = 0.0024;
  public isPointerLocked = false;

  private keysDown = new Set<string>();
  private keysJustPressed = new Set<string>();
  private mouseButtons = new Set<number>();
  private mouseJustPressed = new Set<number>();
  private mouseHoldTime = new Map<number, number>();
  private mouseDeltaX = 0;
  private mouseDeltaY = 0;
  private wheelDelta = 0;
  private canvas: HTMLCanvasElement;
  private enabled = true;

  constructor(canvas: HTMLCanvasElement) {
    this.canvas = canvas;
    this.attachListeners();
  }

  public setEnabled(enabled: boolean): void {
    this.enabled = enabled;
    if (!enabled) {
      this.keysDown.clear();
      this.mouseButtons.clear();
      this.mouseDeltaX = 0;
      this.mouseDeltaY = 0;
    }
  }

  public requestPointerLock(): void {
    if (document.pointerLockElement !== this.canvas && this.canvas.requestPointerLock) {
      try {
        this.canvas.requestPointerLock();
      } catch {
        // Ignore browser pointer lock rejection in automated/headless environments
      }
    }
  }

  public exitPointerLock(): void {
    if (document.pointerLockElement && document.exitPointerLock) {
      document.exitPointerLock();
    }
  }

  private attachListeners(): void {
    window.addEventListener('keydown', (e) => {
      if (e.code === 'Tab' || e.code === 'AltLeft' || e.code === 'Space') {
        if (document.activeElement?.tagName !== 'INPUT') {
          e.preventDefault();
        }
      }
      if (!this.keysDown.has(e.code)) {
        this.keysJustPressed.add(e.code);
      }
      this.keysDown.add(e.code);
    });

    window.addEventListener('keyup', (e) => {
      this.keysDown.delete(e.code);
    });

    window.addEventListener('blur', () => {
      this.keysDown.clear();
      this.mouseButtons.clear();
    });

    document.addEventListener('pointerlockchange', () => {
      this.isPointerLocked = document.pointerLockElement === this.canvas;
    });

    window.addEventListener('mousemove', (e) => {
      if (!this.enabled) return;
      if (this.isPointerLocked || this.mouseButtons.has(1)) {
        this.mouseDeltaX += e.movementX;
        this.mouseDeltaY += e.movementY;
      }
    });

    this.canvas.addEventListener('mousedown', (e) => {
      if (!this.enabled) return;
      if (!this.isPointerLocked && e.button === 0) {
        this.requestPointerLock();
      }
      if (!this.mouseButtons.has(e.button)) {
        this.mouseJustPressed.add(e.button);
        this.mouseHoldTime.set(e.button, performance.now());
      }
      this.mouseButtons.add(e.button);
    });

    window.addEventListener('mouseup', (e) => {
      this.mouseButtons.delete(e.button);
      this.mouseHoldTime.delete(e.button);
    });

    this.canvas.addEventListener('contextmenu', (e) => e.preventDefault());

    this.canvas.addEventListener(
      'wheel',
      (e) => {
        if (!this.enabled) return;
        this.wheelDelta += Math.sign(e.deltaY);
      },
      { passive: true },
    );
  }

  public isDown(code: string): boolean {
    return this.enabled && this.keysDown.has(code);
  }

  public isActionDown(action: keyof KeyBindings): boolean {
    if (!this.enabled) return false;
    const code = this.bindings[action];
    if (action === 'sprint') {
      return this.keysDown.has(code) || this.keysDown.has('ShiftRight');
    }
    if (action === 'dodge') {
      return this.keysDown.has(code) || this.keysDown.has('AltRight');
    }
    return this.keysDown.has(code);
  }

  public wasPressed(code: string): boolean {
    return this.keysJustPressed.has(code);
  }

  public wasActionPressed(action: keyof KeyBindings): boolean {
    const code = this.bindings[action];
    if (action === 'dodge') {
      return this.keysJustPressed.has(code) || this.keysJustPressed.has('AltRight');
    }
    return this.keysJustPressed.has(code);
  }

  public isMouseDown(button: number): boolean {
    return this.enabled && this.mouseButtons.has(button);
  }

  public wasMousePressed(button: number): boolean {
    return this.enabled && this.mouseJustPressed.has(button);
  }

  public consumeMouseDelta(): { dx: number; dy: number } {
    const dx = this.mouseDeltaX;
    const dy = this.mouseDeltaY;
    this.mouseDeltaX = 0;
    this.mouseDeltaY = 0;
    return { dx, dy };
  }

  public consumeWheelDelta(): number {
    const w = this.wheelDelta;
    this.wheelDelta = 0;
    return w;
  }

  public endFrame(): void {
    this.keysJustPressed.clear();
    this.mouseJustPressed.clear();
  }
}
