# Relatório de Qualidade Visual e Aceitação Gráfica — *A Ordem do Saber* (`v4.3-hero-slice`)

**Data:** 2026-12-29  
**Versão Auditada:** `v4.3-hero-slice` (preservando `v4.2-hero-slice` intacta e recuperável)  
**Metodologia:** Estúdio Multiagente (9 especialidades + `docs/STUDIO_SKILLS_MATRIX.md`) com **Independent Visual Auditor** sob o **Protocolo de Aceitação Gráfica v5.0**  
**Resolução de Captura:** `1920 × 1080` (Chromium WebGL 2 via Playwright)

---

## 1. Resumo Executivo e Evolução Honesta

| Versão / Rodada | Pontuação Independente (Pixels) | Draw Calls (Rua Principal) | Erros de Console | Veredito |
| :--- | :---: | :---: | :---: | :--- |
| `v2.0-afterlight` | 60,0 / 100 *(autoavaliação)* | 934 | 0 | Parcial |
| `v4.2-hero-slice` | Aprovada parcialmente pelo usuário | 321 | 0 | Parcial |
| `v4.3` Rodada 1 | `30,0 / 100` | 321 | 0 | `REPROVADO` |
| `v4.3` Rodada 2B | `47,5 / 100` | 275 | 0 | `REPROVADO` |
| **`v4.3` Rodada 3 (Final)** | **`57,5 / 100`** | **`275`** | **`0`** | **`APROVADO COM RESSALVAS`** |

> **Nota de Integridade:** A pontuação de `57,5 / 100` reflete exclusivamente o que é visível nos pixels renderizados em `docs/audit/v43_1080p/*.png`, sem inflar notas pela mera presença de shaders, PBR ou instanciamento.

---

## 2. Matriz de Pontuação (Protocolo v5.0 — 100 Pontos)

| Categoria | Nota (0–5) | Peso Máx. | Pontos | Status |
| :--- | :---: | :---: | :---: | :--- |
| 1. Geometria e Modelagem | 3,0 / 5 | 15 | 9,0 / 15 | APROVADO COM RESSALVAS |
| 2. Materiais e Texturas PBR | 3,0 / 5 | 15 | 9,0 / 15 | APROVADO COM RESSALVAS |
| 3. Iluminação Global (GI) | 2,5 / 5 | 15 | 7,5 / 15 | REPROVADO (< 3) |
| 4. Sombras e Reflexos | 3,5 / 5 | 10 | 7,0 / 10 | APROVADO |
| 5. Personagens e Anatomia | 2,5 / 5 | 10 | 5,0 / 10 | REPROVADO (< 3) |
| 6. Animação e Biomecânica | 2,0 / 5 | 10 | 4,0 / 10 | REPROVADO (< 3) |
| 7. Atmosfera e Efeitos | 3,0 / 5 | 10 | 6,0 / 10 | APROVADO COM RESSALVAS |
| 8. Composição e Direção de Arte | 3,0 / 5 | 10 | 6,0 / 10 | APROVADO COM RESSALVAS |
| 9. Interface / HUD | 4,0 / 5 | 5 | 4,0 / 5 | APROVADO |
| **TOTAL** | — | **100** | **57,5 / 100** | **APROVADO COM RESSALVAS (Decisão Humana)** |

---

## 3. Telemetria Técnica e Testes Obrigatórios

- **Build & Typecheck (`npm run typecheck && npm run build`):** `APROVADO` (0 erros)
- **Testes Unitários (`Vitest`):** `APROVADO` (`4/4` testes passando)
- **Erros de Console / Exceções em Runtime:** `APROVADO` (`0` erros)
- **Draw Calls na Rua Principal (`01_hero_street_1080p.png`):** `275` (`-70,5%` vs `v2.0`, `-14,3%` vs `v4.2`)
- **Triângulos na Rua Principal:** `3.385.363`
- **Biomecânica do Guerreiro (`PlayerController.ts`):** `capeRemoved: true`, `boneCount: 19`, `handGripOffsetCm: 0.00 cm` (`< 2 cm`), `leftFootY: 0.102 m`, `rightFootY: 0.197 m`
- **Desempenho 60 FPS @ 1080p em NVIDIA RTX 3060 (6 GB VRAM):** **`NÃO TESTADO`** *(ambiente remoto sem GPU NVIDIA dedicada; execute `npm run benchmark` localmente na RTX 3060)*

---

## 4. Limitações Reais Remanescentes e Recomendações para v4.4

1. **Montanhas e base da Cidadela (`01`, `03`, `06`):** suavizar as estrias verticais da textura `alpine_snow_rock.png` com ruído triplanar/2D e cobrir o canto inferior direito da base da Cidadela com afloramento rochoso.
2. **Bordas do mapa (`03`, `04`, `07`):** preencher planos abertos de terra marrom atrás do jogador e entre as construções laterais com cercas medievais, arbustos e construções de fundo.
3. **Personagens e Combate (`03`, `04`, `07`):** substituir Mestre Aldric por modelo humano realista (eliminando o choque estilístico com o cavaleiro), remover a cunha cinza lateral do Sentinela, corrigir o rasgo na barra da túnica do Guerreiro e adicionar pose defensiva reativa + faíscas de impacto no combate.
4. **Fidelidade à Referência (`04`, `08`, `01b`):** adotar placa de madeira entalhada rústica no lugar do letreiro luminoso moderno, adicionar mesas/bancos extras no interior da Taverna e ilustrar o minimapa.
