export interface QuestionAlternative {
  letra: string;
  texto: string;
}

export interface LegalQuestion {
  id: string;
  materia: string;
  tema: string;
  subtema: string;
  dificuldade: string;
  banca: string;
  concurso: string;
  ano: number;
  enunciado: string;
  alternativas: QuestionAlternative[];
  gabarito: string;
  fundamentacao: string;
  referencias: string[];
  dataAtualizacao: string;
}

export interface QuestionBankFile {
  bankId: string;
  regionId: string;
  title: string;
  notice: string;
  questions: LegalQuestion[];
}

export interface AnswerResult {
  correct: boolean;
  selectedLetter: string;
  correctLetter: string;
  fundamentacao: string;
  referencias: string[];
  correctCount: number;
  requiredCount: number;
  completedChallenge: boolean;
}

export class QuestionBank {
  public bankMeta: Omit<QuestionBankFile, 'questions'> | null = null;
  public questions: LegalQuestion[] = [];
  private usedInSession = new Set<string>();
  public correctCount = 0;
  public readonly requiredCorrect = 3;

  public async loadFromUrl(url: string): Promise<void> {
    const res = await fetch(url);
    if (!res.ok) throw new Error(`Falha ao carregar banco de questões: ${url}`);
    const data = (await res.json()) as QuestionBankFile;
    this.loadFromObject(data);
  }

  public loadFromObject(data: QuestionBankFile): void {
    this.bankMeta = {
      bankId: data.bankId,
      regionId: data.regionId,
      title: data.title,
      notice: data.notice,
    };
    this.questions = data.questions.filter((q) => this.validateQuestion(q));
  }

  public validateQuestion(q: LegalQuestion): boolean {
    return Boolean(
      q.id &&
        q.materia &&
        q.tema &&
        q.subtema &&
        q.dificuldade &&
        q.banca &&
        q.concurso &&
        typeof q.ano === 'number' &&
        q.enunciado &&
        Array.isArray(q.alternativas) &&
        q.alternativas.length >= 2 &&
        q.gabarito &&
        q.fundamentacao &&
        Array.isArray(q.referencias) &&
        q.dataAtualizacao,
    );
  }

  public setInitialProgress(correctCount: number, answeredIds: string[]): void {
    this.correctCount = correctCount;
    this.usedInSession = new Set(answeredIds);
  }

  public nextQuestion(excludeId?: string): LegalQuestion | null {
    if (this.questions.length === 0) return null;
    let pool = this.questions.filter((q) => !this.usedInSession.has(q.id) && q.id !== excludeId);
    if (pool.length === 0) {
      // Allow revisiting pool if all questions were seen, avoiding immediate repeat
      pool = this.questions.filter((q) => q.id !== excludeId);
    }
    if (pool.length === 0) pool = this.questions;
    return pool[0];
  }

  public submitAnswer(question: LegalQuestion, letter: string): AnswerResult {
    const correct = question.gabarito.toUpperCase() === letter.toUpperCase();
    this.usedInSession.add(question.id);
    if (correct) {
      this.correctCount = Math.min(this.requiredCorrect, this.correctCount + 1);
    }
    return {
      correct,
      selectedLetter: letter,
      correctLetter: question.gabarito,
      fundamentacao: question.fundamentacao,
      referencias: question.referencias,
      correctCount: this.correctCount,
      requiredCount: this.requiredCorrect,
      completedChallenge: this.correctCount >= this.requiredCorrect,
    };
  }
}
