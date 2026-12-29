# Arquitetura Técnica, Orçamentos de Desempenho e Critérios de Aceitação

## 1. Arquitetura Modular (`src/`)
Separação estrita de responsabilidades:
- `src/core/`: Loop principal (`GameEngine`), máquina de estados (`EXPLORATION`, `TAVERN_DIALOG`, `QUIZ`, `PAUSE`, `VICTORY`, `DEFEAT`), gerenciamento de eventos (`EventBus`), entrada configurável (`InputManager`) e persistência (`SaveManager` em `localStorage`).
- `src/rendering/`: Inicialização de renderizador (`RendererManager` — suporte a WebGPU via `three/webgpu` quando disponível com fallback automático para `WebGLRenderer` WebGL 2), ACES Filmic Tone Mapping, pós-processamento (`EffectComposer` + `UnrealBloomPass` moderado), HDRI + PMREM, luz solar direcional com sombras PCFSoftShadowMap, reflexo planar (`Reflector`) nas poças da praça, neblina exponencial e telemetria de desempenho (FPS, frame time, draw calls, triângulos, memória).
- `src/physics/`: Integração com `@dimforge/rapier3d-compat` (`PhysicsWorld`) para colisões estáticas de terreno/edifícios/portão e controlador cinemático de personagem com cápsula, gravidade, salto e detecção de chão.
- `src/characters/`: Carregamento de modelos `.glb`, `AnimationMixer` com crossfade suave, prevenção de *foot sliding* (velocidade da animação sincronizada à velocidade real de deslocamento), controlador do guerreiro (`PlayerController`), troca visual de armas/escudos/armaduras e NPC Mestre Aldric.
- `src/combat/`: Sistema de combate em tempo real (`CombatSystem`), combos de 3 golpes, ataque leve/pesado, defesa com escudo, esquiva com i-frames, consumo/regeneração de estamina, hitboxes sincronizadas com janelas de animação, feedback visual (partículas de faísca/sangue estilizado, camera shake, flash) e IA de inimigos (`EnemyAI` com estados `PATROL`, `ALERT`, `CHASE`, `ATTACK`, `DEFEND`, `RECOVER`, `DEAD`).
- `src/world/`: Montagem da **Vila da Iniciação** (`VillageBuilder`), interior da **Taverna do Códice** (`TavernInterior`), portão animável da Floresta da Privacidade, instanciamento (`InstancedMesh`) de vegetação, pedras, cercas e lanternas, zonas de interação (`InteractionSystem`) e minimapa dinâmico.
- `src/education/`: Carregador de bancos de questões JSON externos (`QuestionBank`), modelo tipado com todos os 14 campos obrigatórios, embaralhamento sem repetição na sessão, validação de resposta e máquina de fluxo do desafio jurídico (`QuizController`).
- `src/progression/`: XP, níveis, inventário, evolução de equipamentos (com atualização visual imediata no personagem), árvore de habilidades, conquistas e desbloqueio de regiões (`ProgressionSystem`).
- `src/audio/`: Áudio espacial e procedural via Web Audio API (`AudioManager`) com canais independentes de volume (Música, Efeitos, Ambiente): passos em pedra/madeira/terra, choque de espadas, impacto em escudo, vento, fogueira/lareira, abertura de porta e fanfarra de recompensa.
- `src/ui/`: HUD medieval discreto com acentos `#06B2B2` (vida, estamina, minimapa, objetivo, progresso do desafio, equipamento, nível, indicador `[E]`), modal cinematográfico de diálogo/questão, inventário (`I`), mapa do reino (`Tab`), árvore de habilidades e menu de pausa/configurações (`Esc`).

## 2. Orçamento de Desempenho (Meta: 60 FPS @ 1920×1080 em RTX 3060 6 GB)
| Métrica | Orçamento Alvo | Estratégia |
|---|---|---|
| Draw calls por frame | ≤ 150 | `InstancedMesh` para árvores, folhagens, cercas, barris e pedras; combinação de malhas estáticas |
| Triângulos visíveis | ≤ 350.000 | Malhas GLB otimizadas via Blender; frustum culling ativo |
| Texturas PBR | 1K–2K (JPG/PNG otimizados) | Reuso de materiais compartilhados (`MaterialLibrary`) |
| Sombras dinâmicas | 1 DirectionalLight (2048×2048) + luzes pontuais sem shadow map nas lanternas | Iluminação dinâmica focada no sol, personagem e interior da taverna |
| VRAM estimada | ≤ 1.2 GB | Bem abaixo do limite de 6 GB da RTX 3060 |

> **Nota sobre validação de hardware na VM:** O ambiente atual de desenvolvimento é uma VM Linux headless sem GPU NVIDIA dedicada. Medições reais de FPS, draw calls e triângulos são coletadas via telemetria integrada no navegador headless, mas a validação final de **60 FPS estáveis em 1920×1080 numa RTX 3060** requer execução na máquina local do usuário com GPU dedicada.

## 3. Critérios Objetivos de Aceitação
1. Compilação limpa (`npm run build` e `tsc --noEmit` sem erros) e testes unitários passando (`npm test`).
2. Carregamento sem erros fatais de console no navegador, exibindo a Vila da Iniciação com iluminação de fim de tarde, materiais PBR reais, poças reflexivas e arquitetura em enxaimel.
3. Personagem jogável em 3ª pessoa com câmera livre, movimentação, sprint, salto, esquiva, ataque leve/pesado e defesa funcionais.
4. Dois inimigos com IA de patrulha/perseguição/ataque/defesa/recuperação derrotáveis em combate.
5. Entrada na Taverna do Códice via `E`, diálogo com Mestre Aldric e resolução de 3 questões jurídicas originais de Direito Digital carregadas de `data/questions/`.
6. Após 3 acertos: desbloqueio da **Espada do Conhecimento** (com alteração visual visível no modelo da espada do jogador) e da chave do portão.
7. Abertura do Portão da Floresta da Privacidade via `E` após conquista da chave.
8. Persistência do estado (nível, XP, equipamentos, questões respondidas, região desbloqueada) via `localStorage`.
9. Manifesto de assets (`docs/ASSETS_MANIFEST.md`) completo com origem, licença, atribuição e uso.
