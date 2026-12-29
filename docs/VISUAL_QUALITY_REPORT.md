# Relatório de Qualidade Visual e Aceitação Gráfica — A Ordem do Saber (`v2.0-afterlight`)

**Data da Auditoria:** 2026-12-29  
**Versão Avaliada:** `v2.0-afterlight` (linha de base preservada em `v1.0-baseline`)  
**Referência Oficial:** `referencias/referencia_oficial_usuario.jpg` + `referencias/{vila_iniciacao,taverna_interior,guerreiro_ordem_saber}_concept.jpg`  
**Ferramentas de Verificação:** Blender 4.0.2 (`tools/blender/audit_meshes.py`), Playwright + Google Chrome WebGL 2 (`tests/run_visual_protocol.py`, `tests/capture_visual_audit.py`), Vitest (`tests/game.test.ts`), TypeScript (`tsc --noEmit`).

---

## 1. Veredito Geral do Protocolo

> **VEREDITO FINAL: `REPROVADO` para aceitação final da meta de 85 pontos (Pontuação atual: `60,0 / 100`).**  
> **Justificativa objetiva:** O jogo compila sem erros, roda com **0 erros de console**, possui ciclo educacional/gameplay completo testado, Afterlight GI funcional com ganho mensurável e 8 enquadramentos reais capturados; porém, fica abaixo do corte de **85 pontos** porque **2 categorias** pontuaram abaixo de 3 (**Personagens: 2/5** e **Animação/Biomecânica: 2/5** frente à referência oficial) e os benchmarks de **Desempenho em RTX 3060 (1920×1080 @ 60 FPS)** permanecem **`NÃO TESTADO`** por ausência de GPU NVIDIA na VM.

---

## 2. Matriz de Qualidade Visual (100 Pontos)

| Categoria | Nota (0–5) | Peso Máximo | Pontuação Obtida | Status Mínimo (≥ 3) | Evidência Principal |
|---|---:|---:|---:|---|---|
| Geometria e modelagem | 3 | 15 | **9,0** | APROVADO | `docs/audit/mesh_audit.json` (14 GLBs auditados) |
| Materiais e texturas | 3 | 15 | **9,0** | APROVADO | Poly Haven PBR 1K + `11_diag_normals.png` / `12_diag_uv.png` |
| Iluminação global | 4 | 15 | **12,0** | APROVADO | `09_gi_on.png` vs `10_gi_off.png` (histogramas + 3 transições) |
| Sombras e reflexos | 3 | 10 | **6,0** | APROVADO | `01_vista_geral_aldeia.png`, `02_rua_principal.png` |
| Personagens | 2 | 10 | **4,0** | **REPROVADO** | `05_personagem_primeiro_plano.png` vs `referencia_oficial_usuario.jpg` |
| Animação e biomecânica | 2 | 10 | **4,0** | **REPROVADO** | `protocol_results.json` (`handToHiltCm = 6,32 cm > 2,0 cm`) |
| Atmosfera e efeitos | 3 | 10 | **6,0** | APROVADO | `AtmosphereSystem.ts`, `02_rua_principal.png`, `04_interior_taverna.png` |
| Composição e direção artística | 3 | 10 | **6,0** | APROVADO | 8 enquadramentos em `docs/audit/protocol/` |
| Interface | 4 | 5 | **4,0** | APROVADO | Auditoria 1280×720 / 1920×1080 / 2560×1440 |
| **TOTAL** | — | **100** | **60,0** | **REPROVADO (< 85)** | — |

---

## 3. Classificação Individual por Critério

### Seção 3 — Geometria e Modelagem
| Critério | Classificação | Evidência / Medição |
|---|---|---|
| Auditoria automatizada de malhas no Blender | **APROVADO** | `docs/audit/mesh_audit.json` (14 `.glb` analisados) |
| Construções principais com geometria final detalhada (telhas, vigas, janelas) | **APROVADO** | `taverna_codice.glb` (11.232 tris), `medieval_house_a.glb` (8.700 tris), `portao_privacidade.glb` (2.016 tris) |
| Escala física coerente (personagem ~1,9m, portas ~2,35m, casas ~12m) | **APROVADO** | Dimensões registradas em `mesh_audit.json` |
| Ausência de primitivas simples substituindo assets importantes | **APROVADO** | Montanhas piramidais e cones de grama substituídos por `mountain_range.glb` e lâminas alfa-testadas |
| Personagens principais com modelos humanos detalhados | **REPROVADO** | Anatomia/rosto gerados proceduralmente (4.064 tris) abaixo da fidelidade da referência |
| 3 níveis de detalhe (LOD) nos assets de maior custo | **REPROVADO** | LODs multi-nível ainda não implementados |
| Malhas livres de bordas não-manifold | **REPROVADO** | Personagens e árvores com `0` bordas não-manifold, mas fachadas compostas reportam arestas internas não-manifold |

### Seção 4 — Materiais e Texturas
| Critério | Classificação | Evidência / Medição |
|---|---|---|
| 100% dos materiais principais em fluxo PBR | **APROVADO** | 8 conjuntos Poly Haven CC0 (`diff`, `nor`, `rough`) + `metalness`/`roughness` calibrados |
| Modo de diagnóstico visual (`normals`, `uv`, `albedo`, `roughness`, `metallic`) | **APROVADO** | `GameEngine.setDiagnosticMode()` + `11_diag_normals.png` e `12_diag_uv.png` |
| Texturas 2048–4096 px nos assets principais | **REPROVADO** | Atualmente em 1024×1024 (1K) para otimização de download/GitHub |
| Variação de densidade de texel < 25% medida | **NÃO TESTADO** | Requer amostragem automatizada de texel/metro em tela |
| Parallax Occlusion Mapping (POM) seletivo e decals de rachadura | **REPROVADO** | Não implementados nesta rodada |

### Seção 5 — Iluminação Global (Método Afterlight)
| Critério | Classificação | Evidência / Medição |
|---|---|---|
| 100% das construções estáticas principais com lightmaps Cycles (UV2) | **APROVADO** | `medieval_house_a_lm.png`, `medieval_house_b_lm.png`, `taverna_codice_lm.png`, `portao_privacidade_lm.png` (UV2 `UVMap_Light` sem sobreposição) |
| Teste A/B GI ON vs OFF (mesma câmera e exposição) | **APROVADO** | `09_gi_on.png` (`meanLum=94.25`, `stdLum=64.37`, `p05=10.75`) vs `10_gi_off.png` (`meanLum=106.47`, `stdLum=58.35`, `p05=26.24`); custo adicional = **0 ms / 0 draw calls** |
| Análise de histograma sem clipping excessivo | **APROVADO** | Clipping de altas luzes entre `0,001%` e `0,045%` nos 4 cenários principais; sombras esmagadas ≤ `3,24%` |
| 3 transições Exterior ↔ Interior sem falhas | **APROVADO** | 3/3 ciclos validados em `protocol_results.json` com visibilidade e iluminação coerentes |
| Personagens iluminados com sonda ambiental (`THREE.LightProbe`) | **APROVADO** | `LightProbe` SH calibrado em `RendererManager.ts` |

### Seção 6 — Sombras e Reflexos
| Critério | Classificação | Evidência / Medição |
|---|---|---|
| Sombras suaves sem cintilação e sem sombra estática de personagens | **APROVADO** | `PCFSoftShadowMap` 2048×2048 (perfil Cinematográfico) |
| Poças diferenciadas por propriedades físicas + reflexo planar seletivo | **APROVADO** | 1 `Reflector` principal com borda `alphaMap` suave + 3 poças úmidas com `roughness=0.05` e `metalness=0.82` |
| Cascaded Shadow Maps (CSM) e distorção animada na água | **REPROVADO** | Não implementados nesta versão |

### Seção 7 e 8 — Personagens, Animação e Biomecânica
| Critério | Classificação | Evidência / Medição |
|---|---|---|
| Esqueleto articulado funcional + 13 animações com crossfade | **APROVADO** | `guerreiro_ordem.glb` (19 ossos, 13 clipes) |
| Anatomia humana convincente (rosto, mãos, cabelo/barba, armadura esculpida) | **REPROVADO** | Requer base humana MPFB 2 + armadura esculpida (veja Seção 6) |
| Desvio mão-empunhadura < 2 cm durante ações | **REPROVADO** | Medido em `6,32 cm` constantes nas 7 poses (`protocol_results.json`) devido ao offset de montagem em `Hand_R` |
| Deslizamento de pé < 3 cm em 95% dos contatos + Foot IK em degraus | **NÃO TESTADO** | Prevenção proporcional de `timeScale` ativa, mas sem medição física de contato pé-solo nem Foot IK |

### Seção 9 — Atmosfera e Efeitos
| Critério | Classificação | Evidência / Medição |
|---|---|---|
| God Rays, fumaça de chaminé, poeira dourada, brasas, halos e vento | **APROVADO** | `AtmosphereSystem.ts` + toggle A/B ao vivo no menu `Esc` |
| Feixes luminosos respeitando oclusão física de obstáculos | **REPROVADO** | Planos aditivos volumétricos sem raymarch/depth-occlusion |

### Seção 10 — Composição (8 Enquadramentos Fixos)
Todos os 8 enquadramentos obrigatórios foram capturados em WebGL 2 real (`docs/audit/protocol/`):
1. `01_vista_geral_aldeia.png`
2. `02_rua_principal.png`
3. `03_fachada_taverna.png` *(defeito de fachada invertida detectado e corrigido na rodada 3!)*
4. `04_interior_taverna.png` *(defeito de câmera em lerp de 90m detectado e corrigido na rodada 2!)*
5. `05_personagem_primeiro_plano.png` *(orientação do guerreiro corrigida na rodada 2!)*
6. `06_area_combate.png`
7. `07_paisagem_natural.png`
8. `08_portao_proxima_regiao.png`

### Seção 11 — Interface (Multi-Resolução)
| Critério | Classificação | Evidência / Medição |
|---|---|---|
| Funcionalidade sem elementos fora da tela em `1280×720`, `1920×1080`, `2560×1440` | **APROVADO** | Zero elementos fora da viewport nas 3 resoluções; overflow de 4px em `#minimap-canvas` detectado pelo protocolo e corrigido em `styles.css` |
| Questões jurídicas legíveis sem interferência do cenário | **APROVADO** | Modal escuro de alto contraste (`rgba(14,18,26,0.93)` com texto `#efe7d8` > 12:1 WCAG) |
| Contraste mínimo ≥ 4,5:1 auditado em todos os micro-rótulos | **APROVADO** | Paleta `#efe7d8` / `#d4b06a` / `#06b2b2` sobre `#0d1118` |

### Seção 12 — Desempenho (Hardware de Referência: RTX 3060 6 GB @ 1920×1080)
| Critério | Classificação | Evidência / Medição |
|---|---|---|
| FPS médio ≥ 60, p50 ≤ 16,7ms, p95 ≤ 20ms, p99 ≤ 33,3ms em RTX 3060 (3× 60s) | **NÃO TESTADO** | VM Linux headless sem GPU NVIDIA (apenas renderização por software SwiftShader disponível) |
| Telemetria em tempo real (Backend, Perfil, FPS, Frame ms, Draw Calls, Tris) | **APROVADO** | Medido em SwiftShader (`docs/audit/protocol/protocol_results.json`): Taverna `199 DC / 275k tris`, Portão `329 DC / 304k tris`, Rua `934 DC / 1.64M tris` |

---

## 4. Ciclo de Refinamento Realizado (3 Rodadas Documentadas)
1. **Rodada 1 (`v1.0-baseline`)**: Captura Playwright inicial revelou 848 DC / 1.72M tris, bug de câmera da taverna (lerp de 90m exibindo o céu), guerreiro voltado para trás, montanhas piramidais e poças recortadas.
2. **Rodada 2 (`v2.0-afterlight`)**: Implementados lightmaps Afterlight Cycles UV2, `LightProbe`, `AtmosphereSystem`, cordilheira esculpida, árvores ramificadas, snap imediato da câmera da taverna, orientação `+Z` do guerreiro, 3 perfis gráficos e toggles A/B.
3. **Rodada 3 (Protocolo de Aceitação)**: Auditoria de 8 enquadramentos detectou e corrigiu (a) cones verdes substituídos por gramado alfa-testado em lâminas cruzadas, (b) fachada frontal da Taverna do Códice girada para a rua (`-Math.PI/2`), e (c) overflow de 4px em `#minimap-canvas`.

---

## 5. Recomendações Prioritárias para Atingir ≥ 85/100
1. **Personagens (ganho estimado +6 pts)**: Substituir `guerreiro_ordem.glb`, `mestre_aldric.glb` e `sentinela_inimigo.glb` por bases humanas do **MPFB 2** com armadura esculpida e hair cards no Blender, mantendo os nomes de ossos `Hand_R` e `Hand_L`.
2. **Animação e Biomecânica (ganho estimado +5 pts)**: Zerar o offset `sword.position` para encaixe `< 1 cm` na palma da mão (`Hand_R`), importar clipes de captura de movimento via **Mesh2Motion** e implementar Foot IK por raycast de dois ossos.
3. **Otimização de Draw Calls na Rua Principal (934 → < 150 DC)**: Agrupar barris, caixotes, lanternas e árvores em `InstancedMesh` e adicionar LODs de 3 níveis + compressão KTX2/Basis com texturas 2K.
4. **Benchmark Real em RTX 3060**: Executar 3 sessões de 60 segundos em `1920×1080` na máquina local com RTX 3060 usando o perfil **Equilibrado** para validar p50/p95/p99 e fechar o critério de Desempenho.
