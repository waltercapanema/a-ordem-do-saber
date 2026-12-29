import { describe, it, expect } from 'vitest';
import rawQuestions from '../data/questions/direito-digital-iniciacao.json';
import { QuestionBank, QuestionBankFile } from '../src/education/QuestionBank';
import { ProgressionSystem, WORLD_REGIONS } from '../src/progression/ProgressionSystem';
import { createDefaultSaveState } from '../src/core/SaveManager';

describe('QuestionBank — Sistema Educacional Jurídico', () => {
  const raw = rawQuestions as QuestionBankFile;

  it('valida todos os 14 campos obrigatórios nas questões externas JSON', () => {
    const bank = new QuestionBank();
    bank.loadFromObject(raw);
    expect(bank.questions.length).toBeGreaterThanOrEqual(6);
    for (const q of bank.questions) {
      expect(bank.validateQuestion(q)).toBe(true);
      expect(q.banca).toContain('Questão Original Demonstrativa');
      expect(q.referencias.length).toBeGreaterThan(0);
    }
  });

  it('exige exatamente 3 acertos para concluir o desafio e permite nova tentativa em caso de erro', () => {
    const bank = new QuestionBank();
    bank.loadFromObject(raw);

    const q1 = bank.nextQuestion()!;
    const wrongLetter = q1.alternativas.find((a) => a.letra !== q1.gabarito)!.letra;
    const wrongRes = bank.submitAnswer(q1, wrongLetter);
    expect(wrongRes.correct).toBe(false);
    expect(wrongRes.correctCount).toBe(0);
    expect(wrongRes.completedChallenge).toBe(false);

    // 3 acertos subsequentes com questões distintas
    let lastId = q1.id;
    for (let i = 1; i <= 3; i++) {
      const q = bank.nextQuestion(lastId)!;
      expect(q.id).not.toBe(lastId);
      const res = bank.submitAnswer(q, q.gabarito);
      expect(res.correct).toBe(true);
      expect(res.correctCount).toBe(i);
      expect(res.completedChallenge).toBe(i === 3);
      lastId = q.id;
    }
  });
});

describe('ProgressionSystem — Evolução, Habilidades e Desbloqueio de Regiões', () => {
  it('desbloqueia Espada do Conhecimento e Floresta da Privacidade após 3 acertos', () => {
    const state = createDefaultSaveState();
    const prog = new ProgressionSystem(state);

    expect(prog.state.equipped.sword).toBe('espada_iniciacao');
    expect(prog.state.unlockedRegions).toEqual(['vila_da_iniciacao']);

    const reward = prog.unlockTavernReward();
    expect(reward.alreadyCompleted).toBe(false);
    expect(reward.leveledUp).toBe(true);
    expect(prog.state.level).toBe(2);
    expect(prog.state.equipped.sword).toBe('espada_conhecimento');
    expect(prog.state.inventory).toContain('espada_conhecimento');
    expect(prog.state.unlockedRegions).toContain('floresta_da_privacidade');
  });

  it('aplica bônus da árvore de habilidades corretamente e contém as 6 regiões do reino', () => {
    const prog = new ProgressionSystem(createDefaultSaveState());
    expect(WORLD_REGIONS.length).toBe(6);
    expect(prog.unlockSkill('golpe_preciso')).toBe(true);
    expect(prog.getComputedBonuses().attackBonus).toBe(8);
  });
});
