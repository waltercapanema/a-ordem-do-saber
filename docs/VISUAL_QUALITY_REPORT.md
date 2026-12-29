# Relatório de Qualidade Visual e Aceitação Gráfica — *A Ordem do Saber* (`v5.0-reconstruction`)

**Data:** 2026-12-29  
**Versão Auditada:** `v5.0-reconstruction` (backups `v4.2-hero-slice` e `v4.3-hero-slice` preservados no GitHub)  
**Metodologia:** Reconstrução planejada em 5 etapas (Auditoria de Assets → Ferramentas → 12 Assets Isolados em Blender Cycles + Three.js → Cena Piloto de 30m → Auditoria Independente Protocolo v5.0).

---

## 1. Evolução Verificada nos Pixels (Independent Visual Auditor)

| Versão | Pontuação Real (100 pts) | Draw Calls (Rua) | Erros de Console | Veredito |
| :--- | :---: | :---: | :---: | :--- |
| `v4.3` Rodada 1 | `30,0 / 100` | 321 | 0 | `REPROVADO` |
| `v4.3` Rodada 2B | `47,5 / 100` | 275 | 0 | `REPROVADO` |
| `v4.3` Rodada 3 | `57,5 / 100` | 275 | 0 | `APROVADO COM RESSALVAS` |
| **`v5.0-reconstruction`** | **`63,5 / 100`** | **`314`** | **`0`** | **`APROVADO COM RESSALVAS`** |

---

## 2. Matriz de Pontuação (Protocolo v5.0 — 100 Pontos)

| Categoria | Nota (0–5) | Peso | Pontos | Delta vs v4.3 | Status |
| :--- | :---: | :---: | :---: | :---: | :--- |
| 1. Geometria e Modelagem | 3,0 / 5 | 15 | 9,0 / 15 | 0,0 | APROVADO COM RESSALVAS |
| 2. Materiais e PBR | 3,5 / 5 | 15 | 10,5 / 15 | +1,5 | APROVADO |
| 3. Iluminação Global (GI) | 3,0 / 5 | 15 | 9,0 / 15 | +1,5 | APROVADO COM RESSALVAS |
| 4. Sombras e Reflexos | 3,5 / 5 | 10 | 7,0 / 10 | 0,0 | APROVADO |
| 5. Personagens e Anatomia | 3,0 / 5 | 10 | 6,0 / 10 | +1,0 | APROVADO COM RESSALVAS |
| 6. Animação e Biomecânica | 2,0 / 5 | 10 | 4,0 / 10 | 0,0 | REPROVADO (< 3) |
| 7. Atmosfera e Efeitos | 3,5 / 5 | 10 | 7,0 / 10 | +1,0 | APROVADO |
| 8. Composição e Direção de Arte | 3,5 / 5 | 10 | 7,0 / 10 | +1,0 | APROVADO |
| 9. Interface / HUD | 4,0 / 5 | 5 | 4,0 / 5 | 0,0 | APROVADO |
| **TOTAL** | — | **100** | **63,5 / 100** | **+6,0** | **APROVADO COM RESSALVAS** |

---

## 3. Verificações Técnicas e Limitações Transparentes

- **Typecheck, Testes (`Vitest 4/4`), Build de Produção e Runtime:** `APROVADO` (`0` erros de console).
- **Desempenho 60 FPS @ 1080p em NVIDIA RTX 3060 6 GB:** **`NÃO TESTADO`** *(VM sem GPU dedicada; execute `npm run benchmark` localmente).*
- **Vitrine Isolada dos 12 Assets:** `docs/audit/v5_isolated/sheets/` (Blender Cycles + Three.js WebGL 2).
- **Capturas da Cena Piloto (1920 × 1080):** `docs/audit/v50_1080p/` (8 enquadramentos + HUD + 4 testes A/B).
- **Principais oportunidades para uma eventual v5.1:** substituir tufos *low-poly* dos pinheiros por folhagem realista de alta resolução, substituir Mestre Aldric por humano realista de estúdio externo (CC0/pago ou geração 3D em GPU dedicada), abrir a porta da taverna com luz interna e adicionar reação defensiva + VFX ao combate (`07`).


---

## Rodada v6.0 — Vertical Slice (Protocolo v5.0 — Auditoria Independente)

- **Data:** 2026-12-29
- **Tag Git:** `v6.0-vertical-slice`
- **Pontuação Independente:** **`65,0 / 100`** (`+1,5` vs `v5.0` `63,5/100`)
- **Veredito:** **`REPROVADO PARA EXPANSÃO / APROVAÇÃO HUMANA PENDENTE`**
- **Ciclo Jurídico E2E:** **APROVADO** (`3/3` questões de Direito Digital → `espada_conhecimento` → `gateOpened: true` → salvo em `localStorage`, `0` erros de console).
- **Backends Testados (`1920 × 1080`):**
  - `WebGL 2 (Classic)`: `369` draw calls, `4.548.738` triângulos, `0` erros de console (`docs/audit/v60_1080p/01_hero_street_1080p.png`).
  - `WebGPURenderer (WebGL2 NodeBackend Fallback)`: `24` draw calls (`-93,5%`), `14.048.760` triângulos, `0` erros de console (`docs/audit/v60_1080p/webgpu_01_hero_street_1080p.png`).
  - `WebGPU Nativo (Dawn/Vulkan na VM sem GPU)`: **`NÃO VALIDADO EM HARDWARE GPU NESTA VM`** (`WebGPU Device Lost` no 1º quadro).
- **Desempenho RTX 3060 6 GB (`1920 × 1080`, 60 FPS):** **`NÃO TESTADO NESTA VM`** (script pronto via `npm run benchmark`).
- **Principais Avanços Comprovados:** Pinheiros e carvalhos realistas `@dgreenheck/ez-tree`, remoção total dos cones geométricos solares, Mestre Aldric proporcional `1:7,5` no exterior e interior da Taverna, `MeshoptDecoder` ativo.
- **Defeitos Críticos Remanescentes para `v6.0.1`:** Base da Cidadela com fresta sobre o céu (`01`, `04`), duas rochas brancas *low-poly* em `03`, reflexo planar TSL ausente na poça em `WebGPURenderer` e contagem elevada de triângulos (`4,55M` / `14,0M`).
