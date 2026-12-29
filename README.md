# A Ordem do Saber — RPG Jurídico 3D (Vertical Slice)

RPG medieval educacional 3D em terceira pessoa desenvolvido com **Three.js**, **TypeScript**, **Vite**, **Rapier Physics** e **Blender 4.0**.

> *"A força permite sobreviver, mas o conhecimento permite avançar."*

## Como Executar
```bash
npm install
npm run dev
```
Abra `http://localhost:5173` em um navegador desktop moderno (Chrome, Edge ou Firefox com WebGL 2 / WebGPU).

### Scripts Disponíveis
- `npm run dev` — servidor de desenvolvimento Vite (porta `5173`)
- `npm run build` — verificação TypeScript + build de produção (`dist/`)
- `npm test` — testes unitários (Vitest) do sistema educacional e progressão
- `npm run typecheck` — checagem estrita de tipos (`tsc --noEmit`)

### Regenerar Assets 3D no Blender (Opcional)
```bash
blender --background --python tools/blender/build_architecture_and_weapons.py
blender --background --python tools/blender/build_characters.py
```

## Controles
- **WASD**: Movimentação
- **Mouse / Roda**: Câmera 3ª pessoa e zoom
- **Clique Esquerdo / Q**: Ataque leve (combo 3 golpes) / Ataque pesado
- **Clique Direito**: Defesa com escudo
- **Shift**: Corrida (sprint)
- **Espaço**: Salto
- **Alt**: Esquiva com invulnerabilidade
- **F**: Fixar alvo em inimigo
- **E**: Interagir (entrar na Taverna do Códice / abrir Portão Norte)
- **I**: Inventário e Árvore de Habilidades
- **Tab**: Mapa das 6 Regiões do Reino
- **Esc**: Pausa e Configurações (sensibilidade do mouse, volumes de música/SFX/ambiente)

## Documentação
- [Documento de Game Design e Direção Artística](docs/GDD.md)
- [Arquitetura Técnica e Orçamentos de Desempenho](docs/ARCHITECTURE.md)
- [Manifesto de Assets e Licenças](docs/ASSETS_MANIFEST.md)
- [Relatório de QA e Testes](docs/QA_REPORT.md)
