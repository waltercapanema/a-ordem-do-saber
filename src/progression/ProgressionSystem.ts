import { SaveState } from '@/core/SaveManager';

export interface EquipmentItem {
  id: string;
  name: string;
  slot: 'sword' | 'shield' | 'armor';
  tier: number;
  bonusLabel: string;
  description: string;
  attackBonus?: number;
  defenseBonus?: number;
}

export interface SkillNode {
  id: string;
  name: string;
  description: string;
  cost: number;
  effect: 'attack' | 'stamina' | 'vitality';
  value: number;
}

export interface WorldRegion {
  id: string;
  name: string;
  subject: string;
  description: string;
  playableInSlice: boolean;
}

export const EQUIPMENT_CATALOG: Record<string, EquipmentItem> = {
  espada_iniciacao: {
    id: 'espada_iniciacao',
    name: 'Espada da Iniciação',
    slot: 'sword',
    tier: 1,
    bonusLabel: '+22 Ataque',
    description: 'Lâmina de aço temperado entregue aos noviços da Ordem do Saber.',
    attackBonus: 0,
  },
  espada_conhecimento: {
    id: 'espada_conhecimento',
    name: 'Espada do Conhecimento',
    slot: 'sword',
    tier: 2,
    bonusLabel: '+36 Ataque • Runas da Ordem',
    description:
      'Forjada com guarda dourada e runas turquesa gravadas após dominar os Fundamentos do Direito Digital.',
    attackBonus: 14,
  },
  escudo_iniciacao: {
    id: 'escudo_iniciacao',
    name: 'Escudo da Confidencialidade',
    slot: 'shield',
    tier: 1,
    bonusLabel: '78% Bloqueio',
    description: 'Escudo heráldico com o brasão da balança da Ordem do Saber.',
    defenseBonus: 10,
  },
  escudo_protecao_dados: {
    id: 'escudo_protecao_dados',
    name: 'Escudo da Proteção de Dados',
    slot: 'shield',
    tier: 2,
    bonusLabel: '88% Bloqueio',
    description: 'Reservado aos guardiões da Floresta da Privacidade (LGPD).',
    defenseBonus: 20,
  },
  armadura_iniciacao: {
    id: 'armadura_iniciacao',
    name: 'Armadura da Integridade',
    slot: 'armor',
    tier: 1,
    bonusLabel: '+120 Vida Máxima',
    description: 'Placas escurecidas sobre gibão acolchoado dos defensores do saber.',
    defenseBonus: 12,
  },
};

export const SKILL_TREE: SkillNode[] = [
  {
    id: 'golpe_preciso',
    name: 'Golpe Fundamentado',
    description: 'Aumenta o dano de todos os ataques com espada em +8.',
    cost: 1,
    effect: 'attack',
    value: 8,
  },
  {
    id: 'vigor_erudito',
    name: 'Vigor do Erudito',
    description: 'Aumenta a Vida Máxima do guerreiro em +30.',
    cost: 1,
    effect: 'vitality',
    value: 30,
  },
  {
    id: 'folego_estrategico',
    name: 'Fôlego Estratégico',
    description: 'Aumenta a Estamina Máxima em +25 para esquivas e bloqueios.',
    cost: 1,
    effect: 'stamina',
    value: 25,
  },
];

export const WORLD_REGIONS: WorldRegion[] = [
  {
    id: 'vila_da_iniciacao',
    name: 'Vila da Iniciação',
    subject: 'Fundamentos do Direito Digital',
    description: 'Aldeia fronteiriça da Ordem do Saber. Abriga a Taverna do Códice.',
    playableInSlice: true,
  },
  {
    id: 'floresta_da_privacidade',
    name: 'Floresta da Privacidade',
    subject: 'LGPD e Proteção de Dados Pessoais',
    description: 'Bosque antigo além do Portão Norte, regido pelos princípios da Lei nº 13.709/2018.',
    playableInSlice: false,
  },
  {
    id: 'fortaleza_das_evidencias',
    name: 'Fortaleza das Evidências',
    subject: 'Provas Digitais e Cadeia de Custódia',
    description: 'Bastião de pedra dedicado à integridade probatória e perícia forense.',
    playableInSlice: false,
  },
  {
    id: 'reino_das_redes',
    name: 'Reino das Redes',
    subject: 'Marco Civil da Internet e Responsabilidade dos Provedores',
    description: 'Cidadela comercial interligada por pontes de comunicação neutras.',
    playableInSlice: false,
  },
  {
    id: 'territorio_das_sombras',
    name: 'Território das Sombras',
    subject: 'Cibercrimes',
    description: 'Terras hostis onde se combatem invasões de dispositivos e fraudes eletrônicas.',
    playableInSlice: false,
  },
  {
    id: 'cidadela_da_ia',
    name: 'Cidadela da Inteligência Artificial',
    subject: 'Regulação, Responsabilidade e Governança da IA',
    description: 'Sede suprema da Ordem do Saber, dedicada aos desafios jurídicos da IA.',
    playableInSlice: false,
  },
];

export class ProgressionSystem {
  public state: SaveState;

  constructor(state: SaveState) {
    this.state = state;
  }

  public grantXp(amount: number): { leveledUp: boolean; newLevel: number } {
    this.state.xp += amount;
    let leveledUp = false;
    while (this.state.xp >= this.state.xpToNext) {
      this.state.xp -= this.state.xpToNext;
      this.state.level += 1;
      this.state.skillPoints += 1;
      this.state.xpToNext = Math.round(this.state.xpToNext * 1.45);
      leveledUp = true;
    }
    return { leveledUp, newLevel: this.state.level };
  }

  public unlockTavernReward(): { alreadyCompleted: boolean; leveledUp: boolean } {
    if (this.state.tavernChallengeCompleted) {
      return { alreadyCompleted: true, leveledUp: false };
    }
    this.state.tavernChallengeCompleted = true;
    if (!this.state.inventory.includes('espada_conhecimento')) {
      this.state.inventory.push('espada_conhecimento');
    }
    this.state.equipped.sword = 'espada_conhecimento';
    if (!this.state.unlockedRegions.includes('floresta_da_privacidade')) {
      this.state.unlockedRegions.push('floresta_da_privacidade');
    }
    this.grantAchievement('Iniciado em Direito Digital');
    const { leveledUp } = this.grantXp(160);
    return { alreadyCompleted: false, leveledUp };
  }

  public unlockSkill(skillId: string): boolean {
    const skill = SKILL_TREE.find((s) => s.id === skillId);
    if (!skill) return false;
    if (this.state.unlockedSkills.includes(skillId)) return false;
    if (this.state.skillPoints < skill.cost) return false;
    this.state.skillPoints -= skill.cost;
    this.state.unlockedSkills.push(skillId);
    return true;
  }

  public equipItem(itemId: string): EquipmentItem | null {
    const item = EQUIPMENT_CATALOG[itemId];
    if (!item || !this.state.inventory.includes(itemId)) return null;
    this.state.equipped[item.slot] = item.id;
    return item;
  }

  public grantAchievement(name: string): boolean {
    if (this.state.achievements.includes(name)) return false;
    this.state.achievements.push(name);
    return true;
  }

  public getComputedBonuses(): { attackBonus: number; hpBonus: number; staminaBonus: number } {
    let attackBonus = 0;
    let hpBonus = 0;
    let staminaBonus = 0;
    for (const sid of this.state.unlockedSkills) {
      const node = SKILL_TREE.find((s) => s.id === sid);
      if (!node) continue;
      if (node.effect === 'attack') attackBonus += node.value;
      if (node.effect === 'vitality') hpBonus += node.value;
      if (node.effect === 'stamina') staminaBonus += node.value;
    }
    return { attackBonus, hpBonus, staminaBonus };
  }

  public getCurrentObjective(): string {
    if (!this.state.tavernChallengeCompleted) {
      return `Visite a Taverna do Códice e acerte 3 questões jurídicas (${this.state.tavernCorrectCount}/3)`;
    }
    if (!this.state.gateOpened) {
      return 'Use a Chave Rúnica no Portão Norte para desbloquear a Floresta da Privacidade';
    }
    return 'Floresta da Privacidade desbloqueada! Continue explorando ou enfrente os sentinelas.';
  }
}
