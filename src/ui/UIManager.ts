import {
  EQUIPMENT_CATALOG,
  ProgressionSystem,
  SKILL_TREE,
  WORLD_REGIONS,
} from '@/progression/ProgressionSystem';
import { AnswerResult, LegalQuestion } from '@/education/QuestionBank';
import { GraphicsProfile, RenderTelemetry } from '@/rendering/RendererManager';

export interface VisualOptions {
  profile: GraphicsProfile;
  afterlightGI: boolean;
  planarReflections: boolean;
  atmosphere: boolean;
  colorGrading: boolean;
}

export interface MinimapState {
  playerX: number;
  playerZ: number;
  playerYaw: number;
  tavernX: number;
  tavernZ: number;
  gateX: number;
  gateZ: number;
  gateOpen: boolean;
  enemies: { x: number; z: number; alive: boolean }[];
}

export interface UIActions {
  onStartQuiz: () => void;
  onExitTavern: () => void;
  onSubmitAnswer: (q: LegalQuestion, letter: string) => AnswerResult;
  onNextQuestion: () => void;
  onClaimReward: () => void;
  onCloseModal: () => void;
  onEquipItem: (itemId: string) => void;
  onUnlockSkill: (skillId: string) => void;
  onUpdateSettings: (s: {
    mouseSensitivity: number;
    musicVolume: number;
    sfxVolume: number;
    ambientVolume: number;
  }) => void;
  onUpdateVisuals: (v: Partial<VisualOptions>) => void;
  onResetSave: () => void;
  onRespawn: () => void;
}

export class UIManager {
  private hudRoot: HTMLElement;
  private modalRoot: HTMLElement;
  private toastContainer: HTMLElement;
  private minimapCanvas!: HTMLCanvasElement;
  private minimapCtx!: CanvasRenderingContext2D;
  private actions: UIActions;

  private hpBarEl!: HTMLElement;
  private staminaBarEl!: HTMLElement;
  private levelEl!: HTMLElement;
  private weaponTagEl!: HTMLElement;
  private objectiveEl!: HTMLElement;
  private pipsEl!: HTMLElement;
  private telemetryEl!: HTMLElement;
  private interactEl!: HTMLElement;
  private interactLabelEl!: HTMLElement;
  private enemyBarEl!: HTMLElement;
  private enemyNameEl!: HTMLElement;
  private enemyFillEl!: HTMLElement;

  constructor(actions: UIActions) {
    this.actions = actions;
    this.hudRoot = document.getElementById('hud-layer')!;
    this.modalRoot = document.getElementById('modal-layer')!;

    this.toastContainer = document.createElement('div');
    this.toastContainer.className = 'toast-container';
    document.body.appendChild(this.toastContainer);

    this.buildHUD();
  }

  public setLoadingProgress(percent: number, status: string): void {
    const bar = document.getElementById('loading-progress');
    const txt = document.getElementById('loading-status');
    if (bar) bar.style.width = `${percent}%`;
    if (txt) txt.textContent = status;
  }

  public hideLoading(): void {
    const el = document.getElementById('loading-screen');
    if (el) el.classList.add('hidden');
  }

  private buildHUD(): void {
    this.hudRoot.innerHTML = `
      <div class="hud-top-left">
        <div class="hud-level-badge">
          <span>Nív</span>
          <strong id="hud-level">1</strong>
        </div>
        <div class="hud-bars">
          <div class="hud-char-name">
            <span>GUERREIRO DA ORDEM</span>
            <span class="hud-weapon-tag" id="hud-weapon">Espada da Iniciação</span>
          </div>
          <div class="bar-track"><div class="bar-fill bar-hp" id="hud-hp" style="width:100%"></div></div>
          <div class="bar-track"><div class="bar-fill bar-stamina" id="hud-stamina" style="width:100%"></div></div>
        </div>
      </div>

      <div class="hud-enemy-bar" id="hud-enemy-bar">
        <div class="hud-enemy-name" id="hud-enemy-name">Sentinela</div>
        <div class="bar-track"><div class="bar-fill bar-hp" id="hud-enemy-fill" style="width:100%"></div></div>
      </div>

      <div class="hud-top-right">
        <div class="minimap-frame">
          <canvas id="minimap-canvas" width="146" height="146"></canvas>
          <div class="minimap-compass">N</div>
        </div>
        <div class="hud-objective-card">
          <div class="hud-region-name">Vila da Iniciação</div>
          <div class="hud-objective-text" id="hud-objective">Visite a Taverna do Códice</div>
          <div class="hud-quiz-pips" id="hud-pips"></div>
        </div>
        <div class="hud-telemetry" id="hud-telemetry">WebGL 2 • -- FPS • -- DC</div>
      </div>

      <div class="hud-interact-prompt" id="hud-interact">
        <span class="key-cap">E</span>
        <span id="hud-interact-label">Interagir</span>
      </div>

      <div class="hud-controls-bar">
        <span><b>WASD</b> Mover</span>
        <span><b>Shift</b> Correr</span>
        <span><b>Espaço</b> Saltar</span>
        <span><b>Alt</b> Esquiva</span>
        <span><b>LMB / Q</b> Ataque</span>
        <span><b>RMB</b> Escudo</span>
        <span><b>F</b> Alvo</span>
        <span><b>E</b> Interagir</span>
        <span><b>I</b> Inventário</span>
        <span><b>Tab</b> Mapa</span>
        <span><b>Esc</b> Pausa</span>
      </div>
    `;

    this.hpBarEl = document.getElementById('hud-hp')!;
    this.staminaBarEl = document.getElementById('hud-stamina')!;
    this.levelEl = document.getElementById('hud-level')!;
    this.weaponTagEl = document.getElementById('hud-weapon')!;
    this.objectiveEl = document.getElementById('hud-objective')!;
    this.pipsEl = document.getElementById('hud-pips')!;
    this.telemetryEl = document.getElementById('hud-telemetry')!;
    this.interactEl = document.getElementById('hud-interact')!;
    this.interactLabelEl = document.getElementById('hud-interact-label')!;
    this.enemyBarEl = document.getElementById('hud-enemy-bar')!;
    this.enemyNameEl = document.getElementById('hud-enemy-name')!;
    this.enemyFillEl = document.getElementById('hud-enemy-fill')!;
    this.minimapCanvas = document.getElementById('minimap-canvas') as HTMLCanvasElement;
    this.minimapCtx = this.minimapCanvas.getContext('2d')!;
  }

  public updateVitals(hp: number, maxHp: number, stamina: number, maxStamina: number): void {
    this.hpBarEl.style.width = `${Math.max(0, Math.min(100, (hp / maxHp) * 100))}%`;
    this.staminaBarEl.style.width = `${Math.max(0, Math.min(100, (stamina / maxStamina) * 100))}%`;
  }

  public updateProgressionHUD(prog: ProgressionSystem): void {
    this.levelEl.textContent = String(prog.state.level);
    const sword = EQUIPMENT_CATALOG[prog.state.equipped.sword];
    this.weaponTagEl.textContent = sword ? sword.name : 'Espada da Iniciação';
    this.objectiveEl.textContent = prog.getCurrentObjective();

    const count = prog.state.tavernCorrectCount;
    const pips = [0, 1, 2]
      .map((i) => `<span class="pip ${i < count ? 'filled' : ''}"></span>`)
      .join('');
    this.pipsEl.innerHTML = `<span>Desafio Jurídico</span>${pips}`;
  }

  public updateInteractionPrompt(label: string | null): void {
    if (label) {
      this.interactLabelEl.textContent = label;
      this.interactEl.classList.add('visible');
    } else {
      this.interactEl.classList.remove('visible');
    }
  }

  public updateEnemyBar(name: string | null, hp = 0, maxHp = 1): void {
    if (!name || hp <= 0) {
      this.enemyBarEl.classList.remove('visible');
      return;
    }
    this.enemyNameEl.textContent = name;
    this.enemyFillEl.style.width = `${Math.max(0, (hp / maxHp) * 100)}%`;
    this.enemyBarEl.classList.add('visible');
  }

  public updateTelemetry(t: RenderTelemetry): void {
    this.telemetryEl.textContent = `${t.backend} • ${t.fps} FPS • ${t.drawCalls} DC • ${Math.round(
      t.triangles / 1000,
    )}k tris`;
  }

  public updateMinimap(m: MinimapState): void {
    const ctx = this.minimapCtx;
    const w = this.minimapCanvas.width;
    const h = this.minimapCanvas.height;
    const cx = w / 2;
    const cy = h / 2;
    const scale = 2.05;

    ctx.clearRect(0, 0, w, h);
    ctx.fillStyle = '#0e141d';
    ctx.fillRect(0, 0, w, h);

    const toMini = (wx: number, wz: number): [number, number] => [
      cx + (wx - m.playerX) * scale,
      cy + (wz - m.playerZ) * scale,
    ];

    // Main north-south cobbled road
    const [rx, rz] = toMini(0, -2);
    ctx.fillStyle = 'rgba(195, 178, 152, 0.25)';
    ctx.fillRect(rx - 11, rz - 66, 22, 132);

    // Tavern icon (amber/teal)
    const [tx, tz] = toMini(m.tavernX, m.tavernZ);
    ctx.fillStyle = '#d4b06a';
    ctx.beginPath();
    ctx.arc(tx, tz, 5.5, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = '#06b2b2';
    ctx.lineWidth = 1.5;
    ctx.stroke();

    // Gate icon (turquoise)
    const [gx, gz] = toMini(m.gateX, m.gateZ);
    ctx.fillStyle = m.gateOpen ? '#2ecc71' : '#06b2b2';
    ctx.fillRect(gx - 7, gz - 3, 14, 6);

    // Enemies (crimson dots)
    for (const e of m.enemies) {
      if (!e.alive) continue;
      const [ex, ez] = toMini(e.x, e.z);
      ctx.fillStyle = '#e0484d';
      ctx.beginPath();
      ctx.arc(ex, ez, 4, 0, Math.PI * 2);
      ctx.fill();
    }

    // Player arrow at center
    ctx.save();
    ctx.translate(cx, cy);
    ctx.rotate(-m.playerYaw + Math.PI);
    ctx.fillStyle = '#ffffff';
    ctx.beginPath();
    ctx.moveTo(0, -7);
    ctx.lineTo(5, 6);
    ctx.lineTo(0, 3);
    ctx.lineTo(-5, 6);
    ctx.closePath();
    ctx.fill();
    ctx.restore();
  }

  public showToast(
    title: string,
    message: string,
    variant: 'info' | 'success' | 'warning' | 'reward' = 'info',
  ): void {
    const el = document.createElement('div');
    el.className = `toast ${variant}`;
    el.innerHTML = `<div class="toast-title">${title}</div><div class="toast-msg">${message}</div>`;
    this.toastContainer.appendChild(el);
    window.setTimeout(() => {
      el.style.opacity = '0';
      el.style.transition = 'opacity 0.35s ease';
      window.setTimeout(() => el.remove(), 380);
    }, 4200);
  }

  public closeModal(): void {
    this.modalRoot.classList.remove('active');
    this.modalRoot.innerHTML = '';
  }

  public showTavernDialog(prog: ProgressionSystem): void {
    this.modalRoot.classList.add('active');
    const completed = prog.state.tavernChallengeCompleted;
    const count = prog.state.tavernCorrectCount;

    this.modalRoot.innerHTML = `
      <div class="modal-card bottom-docked">
        <div class="modal-header">
          <div>
            <div class="modal-kicker">Taverna do Códice • Vila da Iniciação</div>
            <h2 class="modal-title">Mestre Aldric, Guardião dos Pergaminhos</h2>
          </div>
          <span class="badge teal">Acertos: ${count}/3</span>
        </div>
        <p class="dialog-speech">
          ${
            completed
              ? '“Saudações, cavaleiro! Sua mente já provou estar à altura da Ordem do Saber. Com a <b>Espada do Conhecimento</b> e a <b>Chave Rúnica</b>, o Portão Norte para a Floresta da Privacidade obedecerá ao seu chamado.”'
              : '“Entre e aqueça-se junto à lareira, viajante. Os sentinelas lá fora testam o aço da sua lâmina, mas o Portão da Floresta da Privacidade só se abre diante de quem domina os <b>Fundamentos do Direito Digital</b>. Acerte <b>três questões</b> e forjarei para você a <b>Espada do Conhecimento</b>.”'
          }
        </p>
        <div class="btn-row">
          <button class="btn" id="btn-exit-tavern">Sair para a Vila</button>
          ${
            !completed
              ? `<button class="btn btn-primary" id="btn-start-quiz">${
                  count > 0 ? 'Continuar Desafio Jurídico' : 'Iniciar Desafio Jurídico'
                }</button>`
              : `<button class="btn btn-primary" id="btn-start-quiz">Praticar Mais Questões</button>`
          }
        </div>
      </div>
    `;

    document.getElementById('btn-exit-tavern')?.addEventListener('click', () => this.actions.onExitTavern());
    document.getElementById('btn-start-quiz')?.addEventListener('click', () => this.actions.onStartQuiz());
  }

  public showQuestion(question: LegalQuestion, currentCorrect: number, required: number): void {
    this.modalRoot.classList.add('active');
    this.modalRoot.innerHTML = `
      <div class="modal-card bottom-docked">
        <div class="modal-header">
          <div>
            <div class="modal-kicker">${question.materia} • ${question.tema}</div>
            <h2 class="modal-title">${question.subtema}</h2>
          </div>
          <span class="badge teal">Progresso: ${currentCorrect}/${required}</span>
        </div>

        <div class="quiz-meta-row">
          <span class="badge">ID: ${question.id}</span>
          <span class="badge">Nível: ${question.dificuldade}</span>
          <span class="badge">${question.banca}</span>
          <span class="badge">Ano: ${question.ano}</span>
        </div>

        <p class="quiz-enunciado">${question.enunciado}</p>

        <div class="quiz-options" id="quiz-options">
          ${question.alternativas
            .map(
              (alt) => `
            <button class="quiz-option-btn" data-letter="${alt.letra}">
              <span class="quiz-letter">${alt.letra})</span>
              <span>${alt.texto}</span>
            </button>
          `,
            )
            .join('')}
        </div>

        <div id="quiz-feedback-slot"></div>

        <div class="btn-row" id="quiz-actions-row">
          <button class="btn" id="btn-quiz-leave">Retornar à Vila</button>
        </div>
      </div>
    `;

    document.getElementById('btn-quiz-leave')?.addEventListener('click', () => this.actions.onExitTavern());

    const optionBtns = Array.from(
      this.modalRoot.querySelectorAll<HTMLButtonElement>('.quiz-option-btn'),
    );
    optionBtns.forEach((btn) => {
      btn.addEventListener('click', () => {
        const letter = btn.dataset.letter!;
        const res = this.actions.onSubmitAnswer(question, letter);
        optionBtns.forEach((b) => {
          b.disabled = true;
          if (b.dataset.letter === res.correctLetter) b.classList.add('correct');
          else if (b.dataset.letter === letter && !res.correct) b.classList.add('wrong');
        });

        const fbSlot = document.getElementById('quiz-feedback-slot')!;
        fbSlot.innerHTML = `
          <div class="quiz-feedback ${res.correct ? '' : 'wrong'}">
            <strong>${
              res.correct
                ? `Resposta Correta! (${res.correctCount}/${res.requiredCount})`
                : `Resposta Incorreta — Gabarito: ${res.correctLetter}`
            }</strong>
            <p style="margin-top:6px;">${res.fundamentacao}</p>
            <div class="quiz-refs">
              <strong>Referências:</strong> ${res.referencias.join(' • ')}
            </div>
          </div>
        `;

        const actRow = document.getElementById('quiz-actions-row')!;
        if (res.completedChallenge) {
          actRow.innerHTML = `
            <button class="btn btn-primary" id="btn-claim-reward">Receber Recompensa da Ordem</button>
          `;
          document
            .getElementById('btn-claim-reward')
            ?.addEventListener('click', () => this.actions.onClaimReward());
        } else {
          actRow.innerHTML = `
            <button class="btn" id="btn-quiz-leave-2">Sair da Taverna</button>
            <button class="btn btn-primary" id="btn-next-question">${
              res.correct ? 'Próxima Questão' : 'Tentar Nova Questão'
            }</button>
          `;
          document
            .getElementById('btn-quiz-leave-2')
            ?.addEventListener('click', () => this.actions.onExitTavern());
          document
            .getElementById('btn-next-question')
            ?.addEventListener('click', () => this.actions.onNextQuestion());
        }
      });
    });
  }

  public showRewardModal(): void {
    this.modalRoot.classList.add('active');
    this.modalRoot.innerHTML = `
      <div class="modal-card">
        <div class="modal-header">
          <div>
            <div class="modal-kicker">Conhecimento Comprovado • 3/3 Acertos</div>
            <h2 class="modal-title">Recompensa da Ordem do Saber</h2>
          </div>
          <span class="badge teal">+160 XP</span>
        </div>
        <p class="dialog-speech">
          Mestre Aldric ergue um pergaminho selado em turquesa e entrega sua nova lâmina forjada:
        </p>
        <div class="grid-2">
          <div class="item-card equipped">
            <h4>Espada do Conhecimento (Nível 2)</h4>
            <p>Equipada automaticamente! Guarda dourada e runas luminosas turquesa (#06B2B2). Dano aumentado para +36.</p>
          </div>
          <div class="item-card unlocked">
            <h4>Chave Rúnica da Privacidade</h4>
            <p>Aproxima-se do Portão Norte da vila e pressione <b>E</b> para abrir a passagem rumo à <b>Floresta da Privacidade (LGPD)</b>.</p>
          </div>
        </div>
        <div class="btn-row">
          <button class="btn btn-primary" id="btn-finish-reward">Retornar à Vila da Iniciação</button>
        </div>
      </div>
    `;
    document
      .getElementById('btn-finish-reward')
      ?.addEventListener('click', () => this.actions.onExitTavern());
  }

  public showInventoryModal(prog: ProgressionSystem): void {
    this.modalRoot.classList.add('active');
    const itemsHtml = prog.state.inventory
      .map((id) => {
        const item = EQUIPMENT_CATALOG[id];
        if (!item) return '';
        const isEq = prog.state.equipped[item.slot] === item.id;
        return `
          <div class="item-card ${isEq ? 'equipped' : ''}">
            <h4>${item.name} ${isEq ? '• Equipado' : ''}</h4>
            <p><b>${item.bonusLabel}</b> — ${item.description}</p>
            ${
              !isEq
                ? `<button class="btn" style="margin-top:8px;padding:6px 12px;" data-equip="${item.id}">Equipar</button>`
                : ''
            }
          </div>
        `;
      })
      .join('');

    const skillsHtml = SKILL_TREE.map((s) => {
      const owned = prog.state.unlockedSkills.includes(s.id);
      const canBuy = !owned && prog.state.skillPoints >= s.cost;
      return `
        <div class="item-card ${owned ? 'unlocked' : ''}">
          <h4>${s.name} ${owned ? '✓' : `(${s.cost} pt)`}</h4>
          <p>${s.description}</p>
          ${
            canBuy
              ? `<button class="btn btn-primary" style="margin-top:8px;padding:6px 12px;" data-skill="${s.id}">Desbloquear</button>`
              : ''
          }
        </div>
      `;
    }).join('');

    this.modalRoot.innerHTML = `
      <div class="modal-card">
        <div class="modal-header">
          <div>
            <div class="modal-kicker">Nível ${prog.state.level} • XP ${prog.state.xp}/${prog.state.xpToNext}</div>
            <h2 class="modal-title">Inventário & Árvore de Habilidades</h2>
          </div>
          <span class="badge teal">Pontos de Habilidade: ${prog.state.skillPoints}</span>
        </div>

        <h3 style="font-family:var(--font-display);color:var(--brass);font-size:0.95rem;margin-bottom:10px;">Equipamentos</h3>
        <div class="grid-2" style="margin-bottom:18px;">${itemsHtml}</div>

        <h3 style="font-family:var(--font-display);color:var(--brass);font-size:0.95rem;margin-bottom:10px;">Habilidades da Ordem</h3>
        <div class="grid-2" style="margin-bottom:16px;">${skillsHtml}</div>

        <div class="quiz-meta-row">
          <span class="badge">Conquistas: ${
            prog.state.achievements.length > 0 ? prog.state.achievements.join(', ') : 'Nenhuma ainda'
          }</span>
        </div>

        <div class="btn-row">
          <button class="btn btn-primary" id="btn-close-inv">Fechar (I)</button>
        </div>
      </div>
    `;

    this.modalRoot.querySelectorAll<HTMLButtonElement>('[data-equip]').forEach((b) => {
      b.addEventListener('click', () => this.actions.onEquipItem(b.dataset.equip!));
    });
    this.modalRoot.querySelectorAll<HTMLButtonElement>('[data-skill]').forEach((b) => {
      b.addEventListener('click', () => this.actions.onUnlockSkill(b.dataset.skill!));
    });
    document.getElementById('btn-close-inv')?.addEventListener('click', () => this.actions.onCloseModal());
  }

  public showMapModal(prog: ProgressionSystem): void {
    this.modalRoot.classList.add('active');
    const cards = WORLD_REGIONS.map((r) => {
      const unlocked = prog.state.unlockedRegions.includes(r.id);
      return `
        <div class="item-card ${unlocked ? 'unlocked' : ''}">
          <h4>${r.name} ${unlocked ? '• Desbloqueada' : '• Bloqueada'}</h4>
          <p><b style="color:var(--teal)">${r.subject}</b><br/>${r.description}</p>
        </div>
      `;
    }).join('');

    this.modalRoot.innerHTML = `
      <div class="modal-card">
        <div class="modal-header">
          <div>
            <div class="modal-kicker">Cartografia do Reino</div>
            <h2 class="modal-title">Domínios da Ordem do Saber</h2>
          </div>
          <span class="badge teal">${prog.state.unlockedRegions.length}/${WORLD_REGIONS.length} Regiões</span>
        </div>
        <div class="grid-2">${cards}</div>
        <div class="btn-row">
          <button class="btn btn-primary" id="btn-close-map">Fechar (Tab)</button>
        </div>
      </div>
    `;
    document.getElementById('btn-close-map')?.addEventListener('click', () => this.actions.onCloseModal());
  }

  public showPauseModal(prog: ProgressionSystem, visuals?: VisualOptions): void {
    const s = prog.state.settings;
    const v: VisualOptions = visuals ?? {
      profile: 'cinematic',
      afterlightGI: true,
      planarReflections: true,
      atmosphere: true,
      colorGrading: true,
    };
    this.modalRoot.classList.add('active');
    this.modalRoot.innerHTML = `
      <div class="modal-card">
        <div class="modal-header">
          <div>
            <div class="modal-kicker">A Ordem do Saber — Motor Afterlight</div>
            <h2 class="modal-title">Pausa, Gráficos e Configurações</h2>
          </div>
          <span class="badge">Progresso salvo automaticamente</span>
        </div>

        <div class="setting-row">
          <span>Perfil Gráfico</span>
          <div style="display:flex;gap:6px;">
            <button class="btn ${v.profile === 'performance' ? 'btn-primary' : ''}" data-profile="performance">Desempenho</button>
            <button class="btn ${v.profile === 'balanced' ? 'btn-primary' : ''}" data-profile="balanced">Equilibrado</button>
            <button class="btn ${v.profile === 'cinematic' ? 'btn-primary' : ''}" data-profile="cinematic">Cinematográfico</button>
          </div>
        </div>

        <div class="setting-row">
          <span>Testes A/B (Efeitos Visuais)</span>
          <div style="display:flex;flex-wrap:wrap;gap:10px;font-size:0.82rem;">
            <label><input type="checkbox" id="ab-afterlight" ${v.afterlightGI ? 'checked' : ''} /> Afterlight GI</label>
            <label><input type="checkbox" id="ab-reflect" ${v.planarReflections ? 'checked' : ''} /> Reflexos Planares</label>
            <label><input type="checkbox" id="ab-atmo" ${v.atmosphere ? 'checked' : ''} /> Atmosfera/God Rays</label>
            <label><input type="checkbox" id="ab-grade" ${v.colorGrading ? 'checked' : ''} /> Color Grading</label>
          </div>
        </div>

        <div class="setting-row">
          <span>Sensibilidade do Mouse</span>
          <input id="set-sens" type="range" min="0.0008" max="0.006" step="0.0002" value="${s.mouseSensitivity}" />
        </div>
        <div class="setting-row">
          <span>Volume da Música</span>
          <input id="set-music" type="range" min="0" max="1" step="0.05" value="${s.musicVolume}" />
        </div>
        <div class="setting-row">
          <span>Volume de Efeitos (SFX)</span>
          <input id="set-sfx" type="range" min="0" max="1" step="0.05" value="${s.sfxVolume}" />
        </div>
        <div class="setting-row">
          <span>Volume do Ambiente</span>
          <input id="set-amb" type="range" min="0" max="1" step="0.05" value="${s.ambientVolume}" />
        </div>

        <div class="btn-row">
          <button class="btn" id="btn-reset-save">Reiniciar Progresso</button>
          <button class="btn btn-primary" id="btn-resume">Continuar (Esc)</button>
        </div>
      </div>
    `;

    this.modalRoot.querySelectorAll<HTMLButtonElement>('[data-profile]').forEach((b) => {
      b.addEventListener('click', () => {
        const profile = b.dataset.profile as GraphicsProfile;
        this.actions.onUpdateVisuals({ profile });
        this.showPauseModal(prog, { ...v, profile });
      });
    });

    const syncAB = () => {
      this.actions.onUpdateVisuals({
        afterlightGI: (document.getElementById('ab-afterlight') as HTMLInputElement).checked,
        planarReflections: (document.getElementById('ab-reflect') as HTMLInputElement).checked,
        atmosphere: (document.getElementById('ab-atmo') as HTMLInputElement).checked,
        colorGrading: (document.getElementById('ab-grade') as HTMLInputElement).checked,
      });
    };
    ['ab-afterlight', 'ab-reflect', 'ab-atmo', 'ab-grade'].forEach((id) => {
      document.getElementById(id)?.addEventListener('change', syncAB);
    });

    const apply = () => {
      this.actions.onUpdateSettings({
        mouseSensitivity: Number((document.getElementById('set-sens') as HTMLInputElement).value),
        musicVolume: Number((document.getElementById('set-music') as HTMLInputElement).value),
        sfxVolume: Number((document.getElementById('set-sfx') as HTMLInputElement).value),
        ambientVolume: Number((document.getElementById('set-amb') as HTMLInputElement).value),
      });
    };
    ['set-sens', 'set-music', 'set-sfx', 'set-amb'].forEach((id) => {
      document.getElementById(id)?.addEventListener('input', apply);
    });
    document.getElementById('btn-reset-save')?.addEventListener('click', () => this.actions.onResetSave());
    document.getElementById('btn-resume')?.addEventListener('click', () => this.actions.onCloseModal());
  }

  public showDefeatModal(): void {
    this.modalRoot.classList.add('active');
    this.modalRoot.innerHTML = `
      <div class="modal-card" style="text-align:center;">
        <div class="modal-kicker">Você Tombou em Combate</div>
        <h2 class="modal-title" style="margin-bottom:12px;">A Ordem Ainda Precisa de Você</h2>
        <p class="dialog-speech">Recupere suas forças na entrada da Vila da Iniciação e retome sua jornada.</p>
        <div class="btn-row" style="justify-content:center;">
          <button class="btn btn-primary" id="btn-respawn">Levantar Novamente</button>
        </div>
      </div>
    `;
    document.getElementById('btn-respawn')?.addEventListener('click', () => this.actions.onRespawn());
  }
}
