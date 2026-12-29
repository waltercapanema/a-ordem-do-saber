# Visual R&D Lab — Benchmark Obrigatório de 10 Projetos Reais (Item 1)

**Objetivo:** Estudar a arquitetura, licenciamento, técnicas gráficas reais e compatibilidade de 10 referências de ponta em Three.js / WebGL 2 / WebGPU antes de definir o pipeline definitivo de *A Ordem do Saber*. Nenhum cenário, personagem ou asset protegido de terceiros foi copiado.

---

## Matriz Comparativa dos 10 Projetos Pesquisados

| # | Projeto | Stack / Renderizador | Licença | Técnicas Efetivamente Empregadas | Aproveitamento Direto no R&D Lab |
| :-: | :--- | :--- | :---: | :--- | :--- |
| 1 | **The Lone Oak** (`grassworks.techredux.co/the-lone-oak`) | Three.js + WebGPU/TSL | Demo Proprietária (estudo) | Terreno derivado de dados geográficos reais (Hen Mountain, Irlanda do Norte); grama WebGPU instanciada com vento; *screen-space god rays*; pós-processamento e *color grading* focados em atmosfera; cena inteira em **5 MB** a 60 FPS @ 1080p (M1). | **ALTO:** Orçamento ultracompacto de memória, terreno real por elevação, grama instanciada em vento e foco em *lighting/mood* + *god rays*. |
| 2 | **Abandoned House** (`grassworks.techredux.co/forest-demo`) | Three.js + WebGPU/TSL | Demo Proprietária (estudo) | Floresta densa em primeira pessoa com árvores altas, grama variada em camadas, iluminação filtrada pela copa e construção fotogramétrica isolada como ponto focal. | **ALTO:** Composição focada em 1 construção heroica cercada por vegetação multi-camada (exatamente o recorte 30×30m do nosso Lab!). |
| 3 | **EZ-Tree** (`github.com/dgreenheck/ez-tree`) | Three.js (WebGL 2 & WebGPU) | **MIT** (1.907★) | Geração procedural de árvores com ramificação hierárquica real (tronco → galhos primários → secundários → ramos), texturas PBR de casca + *alpha cards* de folhas/agulhas reais e animação de vento. | **ADOÇÃO IMEDIATA:** Instalado via `@dgreenheck/ez-tree` (MIT) nos **LAB A** e **LAB B**, resolvendo definitivamente o gargalo de árvores realistas. |
| 4 | **Sunlit Hall** (`threejs.org/examples/webgpu_demo_hall.html`) | Three.js `WebGPURenderer` + TSL | **MIT** (Three.js) | Iluminação solar intensa + *lightmaps* / *light probes*, TSL `PostProcessing`, `GTAONode` (AO), *bloom* moderado e exposição calibrada em arquitetura de pedra. | **ALTO:** Referência arquitetônica direta para o **LAB B** (`WebGPURenderer` + TSL) e validação de *lightmaps* Cycles UV2 + AO. |
| 5 | **Bruno Simon Folio 2025** (`github.com/brunosimon/folio-2025`) | Three.js + Blender | **MIT** (2.163★) | *Baking* agressivo de iluminação global e sombras de contato no **Blender Cycles (UV2)**, fusão de malhas estáticas para reduzir *draw calls* ao mínimo e compressão de ativos. | **ALTO:** Pipeline de *lightmap* Cycles UV2 na construção medieval e controle rigoroso de *draw calls*. |
| 6 | **Drusniel: Gods' End** (`github.com/danielsobrado/drusniel-gods-end`) | Three.js WebGPU (fallback WebGL 2) + **Rapier** + Vite | Open-source (GitHub) | Mesma stack do nosso RPG! Grama em *tiles* centrados na câmera com LOD, árvores instanciadas + *impostors*, água com reflexo planar + espuma, *Basis/KTX2*, terreno *baked* e perfis *Performance/Balanced/High/Ultra*. | **MUITO ALTO:** Valida tecnicamente que **Three.js + WebGPU (com fallback WebGL 2) + Rapier** suporta RPG medieval 3D completo no navegador. |
| 7 | **Nanite Forest** (`github.com/VictorZakharov/threejs-nanites`) | Three.js WebGPU (Compute Shaders) | **MIT** (195★) | LOD por *clusters/meshlets* dirigido por *compute shaders* na GPU (1M árvores / 1T triângulos). Exige WebGPU nativo (não roda em WebGL 2). | **FUTURO (WebGPU):** Útil quando o jogo escalar florestas massivas; desnecessário para 30×30m, mas comprova o teto de escala do WebGPU. |
| 8 | **Slow Roads** (`web.dev/case-studies/slow-roads`) | Three.js WebGL 2 | Estudo de Caso Google | Terreno procedural contínuo por *splines*, névoa de perspectiva aérea suave integrando horizonte ao céu, física simplificada fora da pista e foco em suavidade a 60 FPS. | **ALTO:** Perspectiva aérea e transição de horizonte sem recortes artificiais + disciplina de orçamento de quadro. |
| 9 | **Takram Three Geospatial** (`github.com/takram-design-engineering/three-geospatial`) | Three.js WebGL 2 & WebGPU | **MIT** (1.881★) | Espalhamento atmosférico físico (Rayleigh + Mie / modelo Bruneton) para céu e perspectiva aérea de longa distância (`@takram/three-atmosphere`). | **ALTO:** Base teórica para calibrar nosso *aerial perspective* azulado sobre terreno DEM e horizonte alpino. |
| 10 | **Three.js WebGPU Examples** (`threejs.org/examples/?q=webgpu`) | Three.js `r172`–`r188` (`WebGPURenderer` + TSL) | **MIT** | `TSL` (*Three.js Shading Language*), `PostProcessing`, `pass()`, `bloom()`, `ao()`, `CSMShadowNode`, `LightProbe`, `MeshStandardNodeMaterial`, com *fallback* automático para `WebGLBackend` quando o navegador não expõe adaptador WebGPU nativo. | **ADOÇÃO IMEDIATA:** Base estrutural do **LAB B** (`three/webgpu` + `three/tsl`) comparado lado a lado com o **LAB A** (`WebGLRenderer`). |

---

## Principais Lições de Engenharia Aplicadas ao Visual R&D Lab

1. **Por que nossas v4.3/v5.0 estagnaram em ~63/100:** Tentamos compensar ativos heterogêneos (árvores procedurais simples, construção sem *lightmap* Cycles real, ausência de controle de calibração PBR) com ajustes no cenário inteiro.
2. **O que os projetos reais de referência fazem diferente:**
   - **Calibram o renderizador primeiro** com um modelo PBR profissional de controle (validando espaço de cor `sRGB`, `NormalMap` OpenGL, `Roughness/Metalness` e `ACESFilmic`).
   - **Usam ferramentas especializadas para vegetação** (`@dgreenheck/ez-tree` MIT + grama instanciada com vento em shader/TSL), nunca cones ou esferas verdes.
   - **Pré-calculam iluminação global real no Blender Cycles (UV2 Lightmap)** na arquitetura estática e combinam com HDRI + `LightProbe` + sombras de contato.
   - **Comprimem geometria e texturas** (`Meshopt` / `KTX2`) mantendo a cena inteira leve (estilo *The Lone Oak*: poucos MBs, poucos *draw calls*).
