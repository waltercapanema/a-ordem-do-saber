# Etapa 1 e Etapa 2 — Auditoria de Assets e Seleção de Ferramentas (*A Ordem do Saber* v5.0)

**Backup Preservado:** `v4.3-hero-slice` (`31c0ce0`) e `v4.2-hero-slice` (`2b37eac`) mantidos intactos no GitHub (`https://github.com/waltercapanema/a-ordem-do-saber`).  
**Código Funcional Preservado:** 100% da arquitetura em `src/` (combate, Rapier, sistema educacional JSON, progressão, áudio, câmera e HUD).

---

## Etapa 1 — Classificação Rigorosa dos Assets Existentes (Baseada nos Pixels Renderizados)

| # | Asset Atual | Arquivo | Classificação v5.0 | Diagnóstico Honesto (Baseado nas Capturas 1080p v4.3) | Ação Planejada na v5.0 |
| :---: | :--- | :--- | :---: | :--- | :--- |
| 1 | **Protagonista (Guerreiro)** | `guerreiro_ordem.glb` | **APRIMORAR** | Silhueta limpa sem capa e boa cota de malha, mas apresenta rasgo triangular na barra da túnica (`02`, `07`), armadura ainda pouco articulada e escudo com cruz templária azul aparecendo sob o emblema (`03`). | Corrigir malha da túnica, reforçar acabamento metálico escuro com desgaste PBR, e substituir espada/escudo por peças reais da Poly Haven com brasão dourado da Ordem integrado. |
| 2 | **Espada e Escudo** | Integrados na malha do guerreiro | **SUBSTITUIR** | A espada original tinha espessura fina e o escudo original carregava pintura azul/branca de cruz templária incompatível com a Ordem do Saber. | Adotar modelos fotogramétricos **CC0 Poly Haven**: `antique_estoc` (aço europeu medieval) e `kite_shield` (escudo medieval com brasão dourado da Balança da Justiça). |
| 3 | **Taverneiro (Mestre Aldric)** | `mestre_aldric.glb` | **SUBSTITUIR** | Mesmo após reescala na v4.3, o modelo original mantém proporções cartunescas (cabeça pequena, antebraços e mãos gigantes), destoando gravemente do protagonista realista. | Reconstruir/substituir por personagem humano adulto com proporção anatômica realista `1:7,5` (base MIT `base_xbot_mit.glb` + vestimenta medieval de taverneiro modelada em Blender com PBR). |
| 4 | **Sentinela (Inimigo)** | `sentinela_inimigo.glb` | **APRIMORAR** | Proporções humanas funcionais e botas restauradas, mas mantém artefato cinza em cunha encostando no chão junto à perna direita (`01`, `04`, `06`, `07`). | Remover completamente a cunha geométrica lateral no Blender, escurecer e envelhecer a armadura (aço gasto + tabardo da guarda) e validar rig. |
| 5 | **Casas Medievais** | `house1_ready.glb`, `house2_ready.glb` | **APRIMORAR** | Arquitetura enxaimel e pedras com boa leitura medieval, mas bases cinzas lisas expostas (`07`) e variação de desgaste moderada. | Envelhecer reboco/madeira, integrar saias de pedra na fundação (zero laje cinza flutuante) e adicionar detalhes de janela/floreiras. |
| 6 | **Taverna do Saber** | `tavern_ready.glb` | **APRIMORAR** | Boa estrutura de pedra/madeira/palha, mas porta fechada chapada e letreiro externo com aparência de painel luminoso moderno (`04`). | Integrar porta arqueada fotogramétrica **Poly Haven `large_castle_door`**, substituir letreiro moderno por placa entalhada em madeira rústica/ferro forjado e manter interior reformulado com bancos/banquetas CC0 (`wooden_stool_01`, `painted_wooden_bench`). |
| 7 | **Portão Medieval** | `gatehouse_ready.glb` | **APRIMORAR** | Boa escala monumental e estandartes carmesim/ouro da Ordem, mas anéis de pedra das torres parecem ligeiramente uniformes. | Reforçar contraste de alvenaria, musgo na base, grade de ferro envelhecido e iluminação de tochas/lanternas (`wooden_lantern_01`). |
| 8 | **Castelo da Cidadela** | `citadel_castle_v41.glb` | **APRIMORAR** | Silhueta multi-torre convincente, mas a quina inferior direita da base aparece recortada contra a encosta clara (`01`, `06`). | Integrar saia rochosa fotogramétrica **Poly Haven `rock_face_01`** envolvendo toda a fundação do castelo no pico da montanha (zero recorte artificial). |
| 9 | **Pinheiro Naturalista** | `hero_pine_ph.glb` | **RECONSTRUIR** | Na v4.2 era ralo; na v4.3 R2 virou cone cartunesco; na R2B virou vareta pelada (`fir_sapling`). Ainda não existe um pinheiro alpino denso e naturalista. | Construir pinheiro alpino multi-galhos em Blender com tronco de casca PBR e centenas de ramagens inclinadas em camadas orgânicas assimétricas (sem cones lisos e sem varetas). |
| 10 | **Terreno Montanhoso** | `alpine_vista.glb` | **RECONSTRUIR** | Na v4.3 R3 o mapeamento UV por anéis gerou estrias verticais borradas e parede branca atrás do jogador (`03`). | Reconstruir terreno por **mapa de elevação (DEM sintético com erosão hidráulica/térmica)** + mapa de textura **planar 2D `2048×2048` (albedo + normal)** sem nenhuma estria UV, com neve real nos cumes e floresta nos vales. |
| 11 | **Pavimento de Paralelepípedos** | `cobble_street_3d.glb` | **APRIMORAR** | Bom relevo e poça com reflexo planar, mas transição seca/úmida na borda da poça é abrupta (`03`, `04`). | Adicionar halo de rugosidade úmida (transição suave seco → pedra molhada escura → lâmina d'água Fresnel) e meios-fios desgastados com musgo. |
| 12 | **Vegetação Complementar** | `tavern_ivy_v41.glb`, `ph_grass`, `ph_fern`, `ph_flowers` | **APRIMORAR / EXPANDIR** | Hera com flores roxas na taverna funcionou muito bem (`04`), mas faltam arbustos densos para fechar bordas de terra nua (`03`, `04`, `07`). | Manter hera e flores, e adicionar arbustos fotogramétricos **Poly Haven CC0** (`shrub_02`, `wild_rooibos_bush`) + pedras com musgo nas bordas da rua. |
| 13 | **Props & Interior Taverna** | `cart_ready.glb`, `wine_barrel_01`, `WoodenTable_01`, `brass_candleholders` | **MANTER** | Fotogrametria CC0 Poly Haven com excelente realismo e acabamento já validados na v4.3 R3 (`08`). | Manter intactos e complementar com `wooden_stool_01`, `painted_wooden_bench` e `wooden_lantern_01`. |

---

## Etapa 2 — Pesquisa, Compatibilidade e Seleção de Ferramentas

### 1. Verificação Real do Ambiente (Hardware e Rede)
- **CPU / RAM:** 4 vCPUs, 15 GB RAM, Linux Ubuntu 24.04.
- **GPU:** **Sem GPU NVIDIA dedicada (`NO_NVIDIA_GPU`)** — renderização headless via Chromium SwiftShader (WebGL 2) e Blender 4.0.2 (CPU).
- **Consequência honesta sobre Geradores 3D por IA locais (TRELLIS.2 / Kimodo / TripoSR):** Exigem GPU CUDA com 12–24 GB VRAM (ou APIs pagas como Meshy/Tripo). Portanto, **não são executáveis localmente nesta VM sem custo externo**, conforme registrado expressamente.
- **Guia Smart3 (`smart3lab.com/.../Smart3_Guia_Jogos_IA_Prompts_3D.html`):** Acesso HTTP automatizado bloqueado por controle de autenticação do site; mantemos os princípios arquiteturais já estabelecidos pelo usuário (Método Afterlight, PBR físico, produção isolada no Blender antes da integração, auditoria independente).
- **Skills de Estúdio (`awesome-gamedev-agent-skills`):** Já analisadas e mapeadas em [STUDIO_SKILLS_MATRIX.md](file:///home/antigravity/ordem-do-saber/docs/STUDIO_SKILLS_MATRIX.md) (MIT) — destaque para produção de assets isolados, `InstancedMesh`, iluminação *Golden Hour* coerente e validação automatizada Playwright.

### 2. Stack de Produção Selecionada para v5.0 (100% Gratuita, CC0 / MIT, Validada)
| Ferramenta / Fonte | Licença | Custo | Papel na v5.0 |
| :--- | :---: | :---: | :--- |
| **Poly Haven API (Fotogrametria GLTF + PBR 2K + HDRI)** | CC0 1.0 | Gratuito | Espada (`antique_estoc`), Escudo (`kite_shield`), Porta Medieval (`large_castle_door`), Arbustos (`shrub_02`, `wild_rooibos_bush`), Penhascos (`rock_face_01`), Mobiliário (`wooden_stool_01`, `painted_wooden_bench`, `wooden_lantern_01`), HDRI *Golden Hour* (`belfast_sunset_puresky`). |
| **Blender 4.0.2 + Python (`bmesh`, Cycles/Workbench)** | GPL | Gratuito | Limpeza de malhas, rigging realista (`1:7,5`), modelagem de pinheiro naturalista, terreno DEM com erosão e **renderização isolada multiângulo dos 12 assets**. |
| **Three.js (WebGL 2) + Playwright** | MIT / Apache-2.0 | Gratuito | Vitrine isolada em tempo real dos 12 assets + reconstrução da cena piloto de 30m + capturas 1080p e testes A/B. |
