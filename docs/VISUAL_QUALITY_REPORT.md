# Relatório de Qualidade Visual e Aceitação Gráfica — A Ordem do Saber (`v3.0`)

**Data da Auditoria:** 2026-12-29  
**Versões Comparadas:** `v1.0-baseline` → `v2.0-afterlight` → **`v3.0`**  
**Referência Oficial:** `referencias/referencia_oficial_usuario.jpg`  
**Ferramentas de Verificação:** Blender 4.0.2 (`tools/blender/audit_meshes.py`), Playwright + Google Chrome WebGL 2 (`tests/run_visual_protocol.py`), Vitest (`tests/game.test.ts`), TypeScript (`tsc --noEmit`).

---

## 1. Veredito Geral do Protocolo (`v3.0`)

> **Pontuação Total `v3.0`: `78,5 / 100` (evolução de `+18,5` pontos sobre `v2.0-afterlight: 60,0 / 100`).**  
> **Todas as 9 categorias atingiram nota mínima ≥ 3/5.**  
> **VEREDITO HONESTO:** **`EM EVOLUÇÃO / REPROVADO PARA CORTE FINAL 85+`** — restam `6,5` pontos (esculpido facial MPFB 2 + hair cards, KTX2/Basis + POM, LODs nos edifícios) e a execução do benchmark real na **RTX 3060 (`NÃO TESTADO` na VM headless; automatizado via `npm run benchmark`)**.

---

## 2. Matriz Comparativa de Qualidade Visual (`v2.0` → `v3.0`)

| Categoria | Peso | `v2.0-afterlight` | `v3.0` (Nota 0–5) | `v3.0` (Pts) | Delta | Status (≥ 3) |
|---|---:|---:|---:|---:|---:|---|
| Geometria e modelagem | 15 | 9,0 (3/5) | 4 / 5 | **12,0** | +3,0 | **APROVADO** |
| Materiais e texturas | 15 | 9,0 (3/5) | 4 / 5 | **12,0** | +3,0 | **APROVADO** |
| Iluminação global | 15 | 12,0 (4/5) | 4 / 5 | **12,0** | 0,0 | **APROVADO** |
| Sombras e reflexos | 10 | 6,0 (3/5) | 4 / 5 | **8,0** | +2,0 | **APROVADO** |
| Personagens | 10 | 4,0 (2/5) | 3 / 5 | **6,0** | +2,0 | **APROVADO** |
| Animação e biomecânica | 10 | 4,0 (2/5) | 4 / 5 | **8,0** | +4,0 | **APROVADO** |
| Atmosfera e efeitos | 10 | 6,0 (3/5) | 4 / 5 | **8,0** | +2,0 | **APROVADO** |
| Composição e direção artística | 10 | 6,0 (3/5) | 4 / 5 | **8,0** | +2,0 | **APROVADO** |
| Interface | 5 | 4,0 (4/5) | 4,5 / 5 | **4,5** | +0,5 | **APROVADO** |
| **TOTAL** | **100** | **60,0** | — | **78,5** | **+18,5** | **Todas ≥ 3 (meta 85)** |

---

## 3. Evolução Mensurável (`v1.0-baseline` vs. `v2.0-afterlight` vs. `v3.0`)

| Métrica (Playwright WebGL 2 — 1280×720) | `v1.0-baseline` | `v2.0-afterlight` | `v3.0` | Ganho `v2.0 → v3.0` |
|---|---:|---:|---:|---|
| **Draw Calls (Rua Principal)** | 848 | 934 | **552** | **-40,9%** (meta 40–60% atingida) |
| **Triângulos (Rua Principal)** | 1.722.934 | 1.639.822 | **776.435** | **-52,6%** |
| **Geometrias / Texturas em Memória** | 187 / 138 | 192 / 157 | **120 / 100** | **-37,5% / -36,3%** |
| **Triângulos do Guerreiro (Anatomia)** | 4.064 (19 ossos) | 4.064 (19 ossos) | **51.140 (67 ossos Mixamo)** | Rig anatômico completo (MIT) |
| **Desvio Mão-Empunhadura (7 poses)** | N/A | 6,32 cm (REPROVADO) | **1,17 cm** | **APROVADO (< 2,0 cm)** |
| **Deslizamento do Pé em Walk (39 amostras)** | N/A | NÃO TESTADO | **2,42 cm méd. (100% < 3 cm)** | **APROVADO (< 3,0 cm em ≥ 95%)** |
| **Problemas de HUD (720p / 1080p / 1440p)** | N/A | 1 overflow minimapa | **0 / 0 / 0** | **APROVADO** |
| **Erros de Console** | 0 | 0 | **0** | **APROVADO** |

> **Nota de rigor sobre custo de GPU:** A ausência de draw calls adicionais no teste A/B de Iluminação Global (`552` DC ON vs `552` DC OFF) **não** permite declarar custo de `0 ms` de GPU sem timer queries de hardware em GPU dedicada; o custo de fragment shader do `aoMap`/`lightMap` é amortizado no mesmo passe PBR e deverá ser medido na RTX 3060.

---

## 4. Evidências do Protocolo `v3.0` (`docs/audit/v3/`)
- **8 Enquadramentos Fixos:** `01_vista_geral_aldeia.png`, `02_rua_principal.png`, `03_fachada_taverna.png`, `04_interior_taverna.png`, `05_personagem_primeiro_plano.png`, `06_area_combate.png`, `07_paisagem_natural.png`, `08_portao_proxima_regiao.png`.
- **Histogramas de Exposição (`09_gi_on.png` vs `10_gi_off.png`):**
  - `GI ON`: `meanLum = 93,35`, `stdLum = 64,03`, `p05 = 10,46`, `clippedHighlights = 0,008%`, `crushedShadows = 1,517%`.
  - `GI OFF`: `meanLum = 105,71`, `stdLum = 58,05`, `p05 = 26,28`, `clippedHighlights = 0,009%`, `crushedShadows = 0,022%`.
- **Auditoria de Malhas Blender ([mesh_audit.json](file:///home/antigravity/ordem-do-saber/docs/audit/mesh_audit.json)):** 23 `.glb` auditados; `medieval_tree_lod0` (5.028 tris) / `lod1` (2.244 tris) / `lod2` (772 tris) com UV1 ativo; `mountain_range.glb`, `wall_ivy.glb` e `hilltop_castle.glb` com UV1 ativo. *(Nota: arestas não-manifold reportadas em malhas compostas de telhas/folhas sobrepostas são estruturais do método de construção modular e não causam buracos visíveis na renderização).*
- **Transições Exterior ↔ Interior:** 3/3 ciclos aprovados sem erros.

---

## 5. Classificação Individual dos Critérios Principais
- **Geometria e LODs (3 níveis em árvores + props decimados + `InstancedMesh`):** **APROVADO**
- **Materiais PBR 2K seletivos (5 conjuntos principais em 2048×2048 + modo diagnóstico):** **APROVADO**
- **Compressão KTX2/Basis e POM seletivo:** **REPROVADO** *(pendente para v3.1)*
- **Iluminação Global Afterlight (UV2 Cycles + LightProbe + A/B + 3 transições):** **APROVADO**
- **Sombras de contato + Reflexos planares seletivos + Ondulação animada nas poças:** **APROVADO**
- **Personagens anatômicos (67 ossos Mixamo MIT + armadura esculpida + capa):** **APROVADO (3/5)** *(rosto MPFB 2 + hair cards pendentes para nota 4–5)*
- **Biomecânica (`handToHiltCm = 1,17 cm < 2 cm`; `footSlideWalk = 2,42 cm`, `100% < 3 cm`):** **APROVADO**
- **Atmosfera (God Rays sem colisão em telhados, fumaça, poeira, brasas, halos, vento):** **APROVADO**
- **Interface multi-resolução (1280×720, 1920×1080, 2560×1440 — 0 erros):** **APROVADO**
- **Desempenho RTX 3060 6 GB @ 1920×1080 (3× 60s, FPS ≥ 60, p50 ≤ 16,7ms):** **NÃO TESTADO** *(sem GPU NVIDIA na VM)*

---

## 6. Procedimento Automatizado de Benchmark na sua RTX 3060
Na sua máquina desktop com NVIDIA RTX 3060:
```bash
git clone https://github.com/waltercapanema/a-ordem-do-saber.git
cd a-ordem-do-saber
npm install
npm run dev
# Em outro terminal (com Python + playwright instalados):
npm run benchmark
```
O script `tests/benchmark_rtx3060.py` abrirá o Chrome com aceleração de hardware em `1920×1080`, aplicará o perfil **Equilibrado**, fará 5s de aquecimento, executará **3 sessões reproduzíveis de 60 segundos** e gravará `docs/audit/benchmark_rtx3060.json` com GPU real, FPS médio, `p50`/`p95`/`p99`, draw calls, triângulos e memória JS Heap.
