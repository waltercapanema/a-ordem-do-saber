import * as THREE from 'three';
import { EventBus, GameMode } from './EventBus';
import { InputManager } from './InputManager';
import { SaveManager } from './SaveManager';
import { RendererManager } from '@/rendering/RendererManager';
import { MaterialLibrary } from '@/rendering/MaterialLibrary';
import { AtmosphereSystem } from '@/rendering/AtmosphereSystem';
import { PhysicsWorld } from '@/physics/PhysicsWorld';
import { AssetLoader } from '@/characters/AssetLoader';
import { PlayerController } from '@/characters/PlayerController';
import { ThirdPersonCamera } from '@/characters/ThirdPersonCamera';
import { VillageBuilder } from '@/world/VillageBuilder';
import { TavernInterior } from '@/world/TavernInterior';
import { EnemyAI } from '@/combat/EnemyAI';
import { CombatSystem } from '@/combat/CombatSystem';
import { QuestionBank, LegalQuestion } from '@/education/QuestionBank';
import { ProgressionSystem } from '@/progression/ProgressionSystem';
import { AudioManager } from '@/audio/AudioManager';
import { UIManager, VisualOptions } from '@/ui/UIManager';

export class GameEngine {
  public events = new EventBus();
  public saveManager = new SaveManager();
  public progression: ProgressionSystem;
  public input: InputManager;
  public rendererManager: RendererManager;
  public materials = new MaterialLibrary();
  public atmosphere!: AtmosphereSystem;
  public physics = new PhysicsWorld();
  public assetLoader: AssetLoader;
  public player: PlayerController;
  public cameraCtrl: ThirdPersonCamera;
  public village: VillageBuilder;
  public tavern = new TavernInterior();
  public combat: CombatSystem;
  public questionBank = new QuestionBank();
  public audio = new AudioManager();
  public ui: UIManager;
  public visualOptions: VisualOptions = {
    profile: 'cinematic',
    afterlightGI: true,
    planarReflections: true,
    atmosphere: true,
    colorGrading: true,
  };

  public mode: GameMode = 'EXPLORATION';
  private clock = new THREE.Clock();
  private elapsed = 0;
  private activeInteractionId: string | null = null;
  private currentQuestion: LegalQuestion | null = null;
  private savedExteriorPos = new THREE.Vector3(3.0, 0, 5.2);
  private savedExteriorYaw = -Math.PI * 0.5;
  private telemetryTimer = 0;
  private rewardCameraTimer = 0;

  constructor(canvas: HTMLCanvasElement) {
    const savedState = this.saveManager.load();
    this.progression = new ProgressionSystem(savedState);
    this.input = new InputManager(canvas);
    this.input.mouseSensitivity = savedState.settings.mouseSensitivity;
    this.input.bindings = { ...savedState.settings.bindings };

    this.audio.setVolumes(
      savedState.settings.musicVolume,
      savedState.settings.sfxVolume,
      savedState.settings.ambientVolume,
    );

    this.rendererManager = new RendererManager(canvas);
    this.atmosphere = new AtmosphereSystem(this.rendererManager.scene);
    this.assetLoader = new AssetLoader(this.materials);
    this.player = new PlayerController(this.assetLoader, this.physics, this.events);
    this.cameraCtrl = new ThirdPersonCamera(this.rendererManager.camera, this.physics);
    this.village = new VillageBuilder(this.physics);
    this.combat = new CombatSystem(this.rendererManager.scene, this.events);

    this.ui = new UIManager({
      onStartQuiz: () => this.startQuiz(),
      onExitTavern: () => this.exitTavern(),
      onSubmitAnswer: (q, letter) => this.handleAnswerSubmit(q, letter),
      onNextQuestion: () => this.presentNextQuestion(),
      onClaimReward: () => this.claimTavernReward(),
      onCloseModal: () => this.setMode('EXPLORATION'),
      onEquipItem: (itemId) => void this.handleEquipItem(itemId),
      onUnlockSkill: (skillId) => this.handleUnlockSkill(skillId),
      onUpdateSettings: (s) => this.handleUpdateSettings(s),
      onUpdateVisuals: (v) => this.setVisualOptions(v),
      onResetSave: () => this.handleResetSave(),
      onRespawn: () => this.handleRespawn(),
    });

    this.bindEvents();
  }

  public async init(): Promise<void> {
    this.ui.setLoadingProgress(15, 'Inicializando renderizador PBR e HDRI...');
    await this.rendererManager.init();

    this.ui.setLoadingProgress(30, 'Carregando texturas PBR e Lightmaps Afterlight...');
    await this.materials.init(this.rendererManager.getMaxAnisotropy());

    this.ui.setLoadingProgress(45, 'Iniciando motor de física Rapier...');
    await this.physics.init();

    this.ui.setLoadingProgress(60, 'Construindo Vila da Iniciação e Taverna do Códice...');
    await Promise.all([
      this.village.build(
        this.rendererManager.scene,
        this.assetLoader,
        this.materials,
        this.atmosphere,
        this.progression.state.gateOpened,
        this.rendererManager.isWebGPURenderer,
      ),
      this.tavern.build(this.rendererManager.scene, this.assetLoader, this.materials, this.atmosphere),
      this.questionBank.loadFromUrl('/data/questions/direito-digital-iniciacao.json'),
    ]);

    this.questionBank.setInitialProgress(
      this.progression.state.tavernCorrectCount,
      this.progression.state.answeredQuestionIds,
    );

    this.ui.setLoadingProgress(80, 'Carregando Guerreiro da Ordem e Sentinelas...');
    await this.player.init(this.progression.state.equipped.sword);
    this.applyProgressionBonuses();
    this.rendererManager.scene.add(this.player.root);
    this.player.setAttackCallback((atk) => {
      const hit = this.combat.resolvePlayerAttack(atk);
      if (hit) this.cameraCtrl.addShake(atk.heavy ? 0.22 : 0.10);
    });

    // Spawn 2 distinct patrolling enemies along the village square and northern approach
    const enemy1 = new EnemyAI(
      {
        id: 'sentinela_desinformacao',
        name: 'Sentinela da Desinformação',
        archetype: 'aggressive',
        spawn: new THREE.Vector3(3.2, 0, -4.0),
        patrolPoints: [new THREE.Vector3(3.2, 0, -4.0), new THREE.Vector3(-3.0, 0, -9.5)],
        maxHp: 90,
        damage: 14,
        xpReward: 65,
      },
      this.events,
      (dmg) => {
        this.player.takeDamage(dmg);
        this.cameraCtrl.addShake(0.16);
      },
    );

    const enemy2 = new EnemyAI(
      {
        id: 'guarda_do_vazio',
        name: 'Guarda do Vazio',
        archetype: 'defensive',
        spawn: new THREE.Vector3(-2.5, 0, -16.5),
        patrolPoints: [new THREE.Vector3(-2.5, 0, -16.5), new THREE.Vector3(3.5, 0, -17.5)],
        maxHp: 110,
        damage: 16,
        xpReward: 85,
      },
      this.events,
      (dmg) => {
        this.player.takeDamage(dmg);
        this.cameraCtrl.addShake(0.18);
      },
    );

    await Promise.all([
      enemy1.init(this.rendererManager.scene, this.assetLoader),
      enemy2.init(this.rendererManager.scene, this.assetLoader),
    ]);
    this.combat.addEnemy(enemy1);
    this.combat.addEnemy(enemy2);

    this.ui.updateProgressionHUD(this.progression);
    this.ui.updateVitals(this.player.hp, this.player.maxHp, this.player.stamina, this.player.maxStamina);

    // Expose debug/QA hooks on window for automated inspection
    (window as unknown as Record<string, unknown>).__ORDEM_DO_SABER__ = this;

    this.ui.setLoadingProgress(100, 'Pronto!');
    window.setTimeout(() => this.ui.hideLoading(), 350);

    // Unlock audio on first user gesture
    const unlockOnce = () => {
      this.audio.unlock();
      window.removeEventListener('pointerdown', unlockOnce);
      window.removeEventListener('keydown', unlockOnce);
    };
    window.addEventListener('pointerdown', unlockOnce);
    window.addEventListener('keydown', unlockOnce);

    this.clock.start();
    this.loop();
  }

  private bindEvents(): void {
    this.events.on('audio:sfx', ({ name, intensity }) => {
      this.audio.playSfx(name, intensity);
    });

    this.events.on('player:damaged', ({ hp, maxHp }) => {
      this.ui.updateVitals(hp, maxHp, this.player.stamina, this.player.maxStamina);
      if (hp <= 0) {
        this.setMode('DEFEAT');
        this.ui.showDefeatModal();
      }
    });

    this.events.on('enemy:damaged', ({ name, hp, maxHp }) => {
      this.ui.updateEnemyBar(name, hp, maxHp);
    });

    this.events.on('enemy:defeated', ({ name, xpReward }) => {
      this.ui.updateEnemyBar(null);
      this.progression.state.enemiesDefeated += 1;
      const { leveledUp, newLevel } = this.progression.grantXp(xpReward);
      if (this.progression.state.enemiesDefeated >= 2) {
        this.progression.grantAchievement('Guardião da Praça');
      }
      this.applyProgressionBonuses();
      this.saveManager.save(this.progression.state);
      this.ui.updateProgressionHUD(this.progression);
      this.ui.showToast(
        `${name} derrotado!`,
        `+${xpReward} XP.${leveledUp ? ` Você alcançou o Nível ${newLevel}!` : ''} Lembre-se: apenas o conhecimento jurídico abre o Portão Norte.`,
        'success',
      );
    });
  }

  private applyProgressionBonuses(): void {
    const b = this.progression.getComputedBonuses();
    this.player.attackDamageBonus = b.attackBonus;
    this.player.maxHp = 120 + b.hpBonus;
    this.player.maxStamina = 100 + b.staminaBonus;
    this.player.hp = Math.min(this.player.hp, this.player.maxHp);
  }

  public setMode(next: GameMode): void {
    const prev = this.mode;
    this.mode = next;
    const isExploration = next === 'EXPLORATION';
    this.input.setEnabled(isExploration);
    if (!isExploration) {
      this.input.exitPointerLock();
    } else {
      this.ui.closeModal();
      this.cameraCtrl.setPreset('EXPLORATION');
    }
    this.events.emit('mode:changed', { mode: next, previous: prev });
  }

  public setDiagnosticMode(
    mode: 'none' | 'albedo' | 'roughness' | 'metallic' | 'normals' | 'uv',
  ): void {
    const scene = this.rendererManager.scene;
    if (mode === 'none') {
      scene.overrideMaterial = null;
      return;
    }
    if (mode === 'normals') {
      scene.overrideMaterial = new THREE.MeshNormalMaterial();
      return;
    }
    if (mode === 'uv') {
      // Checkerboard UV & texel density diagnostic shader
      const c = document.createElement('canvas');
      c.width = 256;
      c.height = 256;
      const ctx = c.getContext('2d')!;
      for (let y = 0; y < 8; y++) {
        for (let x = 0; x < 8; x++) {
          ctx.fillStyle = (x + y) % 2 === 0 ? '#06b2b2' : '#1b2230';
          ctx.fillRect(x * 32, y * 32, 32, 32);
        }
      }
      const tex = new THREE.CanvasTexture(c);
      tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
      scene.overrideMaterial = new THREE.MeshBasicMaterial({ map: tex });
      return;
    }
    // Albedo / Roughness / Metallic flat visualization via MeshBasicMaterial / standard channel inspection
    if (mode === 'albedo') {
      scene.overrideMaterial = new THREE.MeshBasicMaterial({ color: 0xffffff, wireframe: false });
      return;
    }
    if (mode === 'roughness') {
      scene.overrideMaterial = new THREE.MeshStandardMaterial({
        color: 0xffffff,
        roughness: 1.0,
        metalness: 0.0,
      });
      return;
    }
    if (mode === 'metallic') {
      scene.overrideMaterial = new THREE.MeshStandardMaterial({
        color: 0xd0d8e0,
        roughness: 0.2,
        metalness: 1.0,
      });
    }
  }

  public setVisualOptions(patch: Partial<VisualOptions>): void {
    this.visualOptions = { ...this.visualOptions, ...patch };
    const v = this.visualOptions;
    if (patch.profile) {
      this.rendererManager.setProfile(patch.profile);
      if (patch.profile === 'performance') {
        v.planarReflections = false;
        v.atmosphere = false;
      } else if (patch.profile === 'balanced') {
        v.planarReflections = true;
        v.atmosphere = true;
      } else {
        v.planarReflections = true;
        v.atmosphere = true;
      }
    }
    this.materials.setAfterlightEnabled(v.afterlightGI);
    this.village.setPlanarReflectionEnabled(v.planarReflections);
    const isInterior = this.mode === 'TAVERN_INTERIOR' || this.mode === 'QUIZ';
    this.atmosphere.setEnabled(v.atmosphere, isInterior);
    this.rendererManager.setColorGradingEnabled(v.colorGrading);
  }

  public enterTavern(): void {
    this.savedExteriorPos.copy(this.player.position);
    this.savedExteriorYaw = this.player.facingYaw;
    this.events.emit('audio:sfx', { name: 'door' });

    this.village.group.visible = false;
    this.tavern.setVisible(true);
    this.rendererManager.setInteriorAtmosphere(true);
    this.atmosphere.setInteriorMode(true);
    this.player.teleport(this.tavern.playerEntryPos, Math.PI);
    this.player.playAnim('Idle', 0.1);
    this.tavern.setAldricTalking(true);

    this.setMode('TAVERN_INTERIOR');
    this.cameraCtrl.setPreset('DIALOGUE', this.tavern.dialogueCamPos, this.tavern.dialogueLookPos, true);
    this.ui.updateInteractionPrompt(null);
    this.ui.showTavernDialog(this.progression);
  }

  public exitTavern(): void {
    this.events.emit('audio:sfx', { name: 'door' });
    this.tavern.setAldricTalking(false);
    this.tavern.setVisible(false);
    this.village.group.visible = true;
    this.rendererManager.setInteriorAtmosphere(false);
    this.atmosphere.setInteriorMode(false);
    this.player.teleport(this.savedExteriorPos, this.savedExteriorYaw);
    this.setMode('EXPLORATION');
    if (this.rewardCameraTimer > 0) {
      this.cameraCtrl.setPreset('REWARD');
      this.player.playAnim('Victory', 0.12);
    }
  }

  private startQuiz(): void {
    this.setMode('QUIZ');
    this.presentNextQuestion();
  }

  private presentNextQuestion(): void {
    const q = this.questionBank.nextQuestion(this.currentQuestion?.id);
    if (!q) return;
    this.currentQuestion = q;
    this.ui.showQuestion(q, this.questionBank.correctCount, this.questionBank.requiredCorrect);
  }

  private handleAnswerSubmit(q: LegalQuestion, letter: string) {
    const res = this.questionBank.submitAnswer(q, letter);
    if (!this.progression.state.answeredQuestionIds.includes(q.id)) {
      this.progression.state.answeredQuestionIds.push(q.id);
    }
    this.progression.state.tavernCorrectCount = res.correctCount;
    this.saveManager.save(this.progression.state);
    this.ui.updateProgressionHUD(this.progression);

    this.events.emit('audio:sfx', { name: res.correct ? 'correct' : 'wrong' });
    return res;
  }

  private async claimTavernReward(): Promise<void> {
    const { alreadyCompleted } = this.progression.unlockTavernReward();
    this.applyProgressionBonuses();
    await this.player.equipSword(this.progression.state.equipped.sword);
    this.saveManager.save(this.progression.state);
    this.ui.updateProgressionHUD(this.progression);
    this.events.emit('audio:sfx', { name: 'reward' });

    if (!alreadyCompleted) {
      this.rewardCameraTimer = 3.2;
      this.ui.showToast(
        'Espada do Conhecimento Forjada!',
        'Seu equipamento evoluiu visualmente e a Chave Rúnica foi concedida.',
        'reward',
      );
    }
    this.ui.showRewardModal();
  }

  public tryInteractGate(): void {
    if (!this.progression.state.tavernChallengeCompleted) {
      this.events.emit('audio:sfx', { name: 'wrong' });
      this.ui.showToast(
        'Portão Selado pela Ordem',
        'A força permite sobreviver, mas apenas o conhecimento permite avançar. Acerte 3 questões na Taverna do Códice primeiro.',
        'warning',
      );
      return;
    }

    if (!this.progression.state.gateOpened) {
      this.progression.state.gateOpened = true;
      this.progression.grantAchievement('Caminho da Privacidade');
      this.village.openGate();
      this.saveManager.save(this.progression.state);
      this.ui.updateProgressionHUD(this.progression);
      this.events.emit('audio:sfx', { name: 'gate_open' });
      this.ui.showToast(
        'Portão da Floresta da Privacidade Aberto!',
        'Você completou o ciclo da Vila da Iniciação! A próxima região do reino está desbloqueada.',
        'reward',
      );
    } else {
      this.ui.showToast(
        'Floresta da Privacidade',
        'A passagem está livre! Este Vertical Slice conclui a Vila da Iniciação (Fundamentos do Direito Digital).',
        'info',
      );
    }
  }

  private async handleEquipItem(itemId: string): Promise<void> {
    const item = this.progression.equipItem(itemId);
    if (!item) return;
    if (item.slot === 'sword') {
      await this.player.equipSword(item.id);
    }
    this.saveManager.save(this.progression.state);
    this.ui.updateProgressionHUD(this.progression);
    this.ui.showInventoryModal(this.progression);
  }

  private handleUnlockSkill(skillId: string): void {
    if (this.progression.unlockSkill(skillId)) {
      this.applyProgressionBonuses();
      this.player.hp = this.player.maxHp;
      this.saveManager.save(this.progression.state);
      this.ui.updateVitals(this.player.hp, this.player.maxHp, this.player.stamina, this.player.maxStamina);
      this.ui.showInventoryModal(this.progression);
      this.events.emit('audio:sfx', { name: 'correct' });
    }
  }

  private handleUpdateSettings(s: {
    mouseSensitivity: number;
    musicVolume: number;
    sfxVolume: number;
    ambientVolume: number;
  }): void {
    this.progression.state.settings.mouseSensitivity = s.mouseSensitivity;
    this.progression.state.settings.musicVolume = s.musicVolume;
    this.progression.state.settings.sfxVolume = s.sfxVolume;
    this.progression.state.settings.ambientVolume = s.ambientVolume;
    this.input.mouseSensitivity = s.mouseSensitivity;
    this.audio.setVolumes(s.musicVolume, s.sfxVolume, s.ambientVolume);
    this.saveManager.save(this.progression.state);
  }

  private handleResetSave(): void {
    this.saveManager.reset();
    window.location.reload();
  }

  private handleRespawn(): void {
    this.player.healFull();
    this.player.teleport(new THREE.Vector3(0, 0, 22), Math.PI);
    this.setMode('EXPLORATION');
  }

  private handleGlobalShortcuts(): void {
    if (this.input.wasPressed('Escape')) {
      if (this.mode === 'EXPLORATION') {
        this.setMode('PAUSE');
        this.ui.showPauseModal(this.progression, this.visualOptions);
      } else if (this.mode === 'PAUSE' || this.mode === 'INVENTORY' || this.mode === 'MAP') {
        this.setMode('EXPLORATION');
      } else if (this.mode === 'TAVERN_INTERIOR' || this.mode === 'QUIZ') {
        this.exitTavern();
      }
      return;
    }

    if (this.input.wasActionPressed('inventory')) {
      if (this.mode === 'EXPLORATION') {
        this.setMode('INVENTORY');
        this.ui.showInventoryModal(this.progression);
      } else if (this.mode === 'INVENTORY') {
        this.setMode('EXPLORATION');
      }
      return;
    }

    if (this.input.wasActionPressed('map')) {
      if (this.mode === 'EXPLORATION') {
        this.setMode('MAP');
        this.ui.showMapModal(this.progression);
      } else if (this.mode === 'MAP') {
        this.setMode('EXPLORATION');
      }
      return;
    }

    if (this.mode === 'EXPLORATION') {
      if (this.input.wasActionPressed('lockTarget')) {
        const locked = this.combat.toggleLockOn(this.player.position);
        this.ui.updateEnemyBar(locked ? locked.name : null, locked?.hp ?? 0, locked?.maxHp ?? 1);
      }
      if (this.input.wasActionPressed('interact') && this.activeInteractionId) {
        this.player.playAnim('Interact', 0.1);
        if (this.activeInteractionId === 'enter_tavern') {
          this.enterTavern();
        } else if (this.activeInteractionId === 'gate_privacy') {
          this.tryInteractGate();
        }
      }
    }
  }

  private updateInteractions(): void {
    if (this.mode !== 'EXPLORATION') {
      this.activeInteractionId = null;
      this.ui.updateInteractionPrompt(null);
      return;
    }
    let foundId: string | null = null;
    let foundLabel: string | null = null;
    for (const pt of this.village.interactions) {
      if (this.player.position.distanceTo(pt.position) <= pt.radius) {
        foundId = pt.id;
        foundLabel = pt.label;
        break;
      }
    }
    this.activeInteractionId = foundId;
    this.ui.updateInteractionPrompt(foundLabel);
  }

  private loop = (): void => {
    requestAnimationFrame(this.loop);
    if ((window as unknown as Record<string, unknown>).__CAPTURE_PAUSE__) return;
    const dt = Math.min(this.clock.getDelta(), 0.05);
    this.elapsed += dt;

    this.handleGlobalShortcuts();

    if (this.rewardCameraTimer > 0 && this.mode === 'EXPLORATION') {
      this.rewardCameraTimer -= dt;
      if (this.rewardCameraTimer <= 0) {
        this.cameraCtrl.setPreset('EXPLORATION');
      }
    }

    const canControl = this.mode === 'EXPLORATION' && this.rewardCameraTimer <= 0;
    this.player.update(dt, this.input, this.cameraCtrl, canControl);
    this.combat.update(dt, this.player.position, !this.player.isDead, this.mode === 'EXPLORATION');

    this.village.update(dt, this.elapsed);
    this.tavern.update(dt, this.elapsed);
    this.atmosphere.update(dt, this.elapsed);
    this.updateInteractions();

    const lockedPos = this.combat.lockedEnemy ? this.combat.lockedEnemy.position : null;
    this.cameraCtrl.update(dt, this.player.position, this.input, lockedPos);

    if (this.mode === 'EXPLORATION') {
      this.rendererManager.updateSunTarget(this.player.position);
      this.ui.updateVitals(this.player.hp, this.player.maxHp, this.player.stamina, this.player.maxStamina);
      this.ui.updateMinimap({
        playerX: this.player.position.x,
        playerZ: this.player.position.z,
        playerYaw: this.player.facingYaw,
        tavernX: this.village.tavernDoorPos.x,
        tavernZ: this.village.tavernDoorPos.z,
        gateX: this.village.gatePos.x,
        gateZ: this.village.gatePos.z,
        gateOpen: this.progression.state.gateOpened,
        enemies: this.combat.enemies.map((e) => ({
          x: e.position.x,
          z: e.position.z,
          alive: e.state !== 'DEAD',
        })),
      });
    }

    this.rendererManager.render(dt);

    this.telemetryTimer += dt;
    if (this.telemetryTimer >= 0.4) {
      this.telemetryTimer = 0;
      this.ui.updateTelemetry(this.rendererManager.getTelemetry());
    }

    this.input.endFrame();
  };
}
