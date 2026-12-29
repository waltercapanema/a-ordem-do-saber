import { KeyBindings, DEFAULT_KEY_BINDINGS } from './InputManager';

export interface SaveState {
  version: number;
  savedAt: string;
  level: number;
  xp: number;
  xpToNext: number;
  skillPoints: number;
  unlockedSkills: string[];
  equipped: {
    sword: string;
    shield: string;
    armor: string;
  };
  inventory: string[];
  achievements: string[];
  unlockedRegions: string[];
  answeredQuestionIds: string[];
  tavernCorrectCount: number;
  tavernChallengeCompleted: boolean;
  gateOpened: boolean;
  enemiesDefeated: number;
  settings: {
    mouseSensitivity: number;
    musicVolume: number;
    sfxVolume: number;
    ambientVolume: number;
    bindings: KeyBindings;
  };
}

const STORAGE_KEY = 'ordem_do_saber_save_v1';

export function createDefaultSaveState(): SaveState {
  return {
    version: 1,
    savedAt: new Date().toISOString(),
    level: 1,
    xp: 0,
    xpToNext: 150,
    skillPoints: 1,
    unlockedSkills: [],
    equipped: {
      sword: 'espada_iniciacao',
      shield: 'escudo_iniciacao',
      armor: 'armadura_iniciacao',
    },
    inventory: ['espada_iniciacao', 'escudo_iniciacao', 'armadura_iniciacao'],
    achievements: [],
    unlockedRegions: ['vila_da_iniciacao'],
    answeredQuestionIds: [],
    tavernCorrectCount: 0,
    tavernChallengeCompleted: false,
    gateOpened: false,
    enemiesDefeated: 0,
    settings: {
      mouseSensitivity: 0.0024,
      musicVolume: 0.45,
      sfxVolume: 0.72,
      ambientVolume: 0.50,
      bindings: { ...DEFAULT_KEY_BINDINGS },
    },
  };
}

export class SaveManager {
  public load(): SaveState {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) return createDefaultSaveState();
      const parsed = JSON.parse(raw) as Partial<SaveState>;
      const base = createDefaultSaveState();
      return {
        ...base,
        ...parsed,
        equipped: { ...base.equipped, ...(parsed.equipped ?? {}) },
        settings: {
          ...base.settings,
          ...(parsed.settings ?? {}),
          bindings: { ...base.settings.bindings, ...(parsed.settings?.bindings ?? {}) },
        },
      };
    } catch {
      return createDefaultSaveState();
    }
  }

  public save(state: SaveState): void {
    try {
      state.savedAt = new Date().toISOString();
      localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
    } catch {
      // Ignore storage quota errors in private/restricted browsers
    }
  }

  public reset(): SaveState {
    try {
      localStorage.removeItem(STORAGE_KEY);
    } catch {
      // ignore
    }
    return createDefaultSaveState();
  }
}
