export type GameMode =
  | 'EXPLORATION'
  | 'TAVERN_INTERIOR'
  | 'QUIZ'
  | 'INVENTORY'
  | 'MAP'
  | 'PAUSE'
  | 'VICTORY'
  | 'DEFEAT';

export interface GameEvents {
  'mode:changed': { mode: GameMode; previous: GameMode };
  'player:damaged': { amount: number; hp: number; maxHp: number };
  'player:healed': { amount: number; hp: number; maxHp: number };
  'player:stamina': { stamina: number; maxStamina: number };
  'enemy:damaged': { enemyId: string; name: string; amount: number; hp: number; maxHp: number };
  'enemy:defeated': { enemyId: string; name: string; xpReward: number };
  'combat:hit': { position: { x: number; y: number; z: number }; heavy: boolean; blocked: boolean };
  'interaction:prompt': { label: string | null; key: string };
  'interaction:trigger': { targetId: string };
  'quiz:started': { bankId: string };
  'quiz:answered': { correct: boolean; correctCount: number; required: number };
  'quiz:completed': { rewardId: string };
  'progression:updated': void;
  'equipment:changed': { slot: 'sword' | 'shield' | 'armor'; itemId: string };
  'gate:unlocked': { regionId: string };
  'toast:show': { title: string; message: string; variant?: 'info' | 'success' | 'warning' | 'reward' };
  'audio:sfx': { name: string; intensity?: number };
}

type Listener<T> = (payload: T) => void;

export class EventBus {
  private listeners = new Map<keyof GameEvents, Set<Listener<unknown>>>();

  on<K extends keyof GameEvents>(event: K, listener: Listener<GameEvents[K]>): () => void {
    let set = this.listeners.get(event);
    if (!set) {
      set = new Set();
      this.listeners.set(event, set);
    }
    set.add(listener as Listener<unknown>);
    return () => set?.delete(listener as Listener<unknown>);
  }

  emit<K extends keyof GameEvents>(event: K, payload: GameEvents[K]): void {
    const set = this.listeners.get(event);
    if (!set) return;
    for (const listener of set) {
      listener(payload);
    }
  }
}
