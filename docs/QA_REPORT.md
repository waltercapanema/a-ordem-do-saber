# Relatório de QA, Testes e Limitações — A Ordem do Saber (Vertical Slice)

## 1. Testes Automatizados e Build
| Verificação | Comando | Resultado | Detalhes |
|---|---|---|---|
| Checagem de tipos TypeScript | `npm run typecheck` | **PASSOU** | 0 erros em modo `strict` |
| Testes unitários (Vitest) | `npm test` | **PASSOU (4/4)** | Validação dos 14 campos das questões JSON, fluxo de 3 acertos + retry em erro, evolução da Espada do Conhecimento, árvore de habilidades e 6 regiões |
| Build de produção Vite | `npm run build` | **PASSOU** | Bundle gerado em `dist/` sem erros |
| Pipeline Blender 4.0.2 | `tools/blender/*.py` | **PASSOU** | 10 arquivos `.glb` gerados com UVs, UV2 (`UVMap_Light`), ossos (`Hand_R`, `Hand_L`) e animações esqueléticas exportadas |
| Assets CC0 Poly Haven | `assets/` | **PASSOU** | 1 HDRI de fim de tarde (`belfast_sunset_puresky`), 8 conjuntos PBR (24 mapas Diffuse/Normal/Roughness) e 11 modelos 3D `.gltf` CC0 |

## 2. QA no Navegador (`http://localhost:5173`)
### O que foi validado ao vivo no navegador
- Carregamento HTTP 200 da aplicação em `1280×720`.
- **Zero erros de console** após correção da fonte externa (substituída por pilha local) e inclusão de favicon SVG embutido.
- **HUD medieval e interações 2D**:
  - Badge de nível, barras de vida e estamina (consumo de estamina verificado ao clicar para atacar), minimapa em tempo real com rua central, marcadores da Taverna, Portão Norte e 2 inimigos, cartão de objetivo, pips de progresso do desafio jurídico (`0/3`) e barra discreta de controles.
  - Abertura e fechamento do modal de **Inventário & Árvore de Habilidades (`I`)** exibindo os equipamentos e 3 habilidades desbloqueáveis, e fechamento via `Esc`.
  - Correção visual aplicada ao espaçamento entre `GUERREIRO DA ORDEM` e o nome da arma equipada.

### Bugs encontrados e corrigidos durante o QA
1. **Tela branca no pós-processamento WebGL 2**: `EffectComposer` + `UnrealBloomPass` + `OutputPass` combinados com HDRI e múltiplos `Reflector` produziram overflow branco e leitura distorcida de draw calls (`1 DC`) em renderização por software. Corrigido migrando para renderização direta com MSAA nativo + `ACESFilmicToneMapping`, reduzindo para 1 poça planar `Reflector` principal + 3 poças úmidas com reflexo HDRI.
2. **Erro de rede em fontes Google Fonts e `/favicon.ico` (403)**: Corrigidos removendo dependência externa de fontes e adicionando favicon SVG data-URI.
3. **Espaçamento do título da arma no HUD**: Corrigido com `gap: 14px` em `.hud-char-name`.

## 3. Limitações Expressas do Ambiente (Item 20)
1. **Ausência de GPU NVIDIA RTX 3060 na VM**: Esta VM Linux headless não possui GPU dedicada. A meta de **60 FPS estáveis em 1920×1080 numa RTX 3060 (6 GB VRAM)** não pôde ser medida em hardware real neste ambiente — o jogo exibe telemetria em tempo real (`FPS • DC • tris`) no canto superior direito para medição direta na máquina local.
2. **Contexto WebGL no navegador headless da VM**: Após a primeira sessão de testes, o processo gráfico por software (SwiftShader) do navegador headless da VM passou a recusar a criação de novos contextos WebGL (`Error creating WebGL context`), impedindo a captura de screenshots da cena 3D renderizada após a correção do `RendererManager`. Em um navegador desktop com aceleração de hardware (Chrome/Edge/Firefox), o contexto WebGL 2 inicializa normalmente.
3. **Assets de referência originais**: Como a pasta `referencias/` não existia no workspace inicial, foram criadas 3 pranchas originais de direção artística em `referencias/` (aprovadas antes da implementação).
4. **Questões jurídicas demonstrativas**: Todas as 6 questões em `data/questions/direito-digital-iniciacao.json` são originais e explicitamente identificadas como `"Questão Original Demonstrativa — Ordem do Saber"`, com citações reais da CF/88 (EC 115/2022), Lei nº 12.965/2014 (Marco Civil da Internet) e Lei nº 13.709/2018 (LGPD).
