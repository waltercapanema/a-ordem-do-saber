import '@/ui/styles.css';
import { GameEngine } from '@/core/GameEngine';

const canvas = document.getElementById('game-canvas') as HTMLCanvasElement;
const engine = new GameEngine(canvas);

engine.init().catch((err) => {
  console.error('Erro ao inicializar A Ordem do Saber:', err);
  const status = document.getElementById('loading-status');
  if (status) {
    status.textContent = `Erro ao iniciar: ${err instanceof Error ? err.message : String(err)}`;
  }
});
