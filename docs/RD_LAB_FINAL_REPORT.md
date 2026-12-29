# Relatório Técnico — Visual R&D Lab (*A Ordem do Saber*)

**Data:** 2026-12-29  
**Escopo:** Laboratório gráfico independente (`rd-lab-a.html`, `rd-lab-b.html`, `rd-lab/sceneFactory.ts`, `tools/blender/build_rd_lab_assets.py`) preservando 100% do RPG em `src/`.

## 1. Benchmark (10 Projetos Reais)
Consulte [RD_LAB_BENCHMARK.md](file:///home/antigravity/ordem-do-saber/docs/RD_LAB_BENCHMARK.md). Destaque para adoção imediata de `@dgreenheck/ez-tree` (MIT), `meshoptimizer` (MIT) e arquitetura `WebGPURenderer + TSL` com *fallback* WebGL 2 (validada por *Drusniel: Gods' End* e *Sunlit Hall*).

## 2. Calibração PBR (Blender Cycles vs Three.js)
- **Controle:** `qc_damaged_helmet.glb` (Khronos) e `antique_estoc` (Poly Haven CC0) renderizados sob o mesmo HDRI (`belfast_sunset_puresky_1k.hdr`).
- **Resultado:** Paridade visual quase 1:1 em `sRGB`, `NormalMap`, `Roughness/Metalness` e `ACESFilmic`. O gargalo de qualidade das versões v4/v5 estava nos modelos de árvores e arquitetura, não no renderizador.
- **Visualizador glTF independente (Babylon.js CDN):** `NÃO TESTADO` (CDN externo bloqueado/timeout no sandbox).

## 3. LAB A (WebGL 2) vs LAB B (`WebGPURenderer` + TSL) — `1920 × 1080`
- **LAB A (`WebGLRenderer`):** `335` draw calls, `1.378.502` triângulos, `20,4–34,0 ms` submit CPU (SwiftShader), reflexo planar nativo via `Reflector.js`.
- **LAB B (`WebGPURenderer + TSL`):** **`24–30` draw calls** (-91%), `12,3–14,7 ms` submit CPU (SwiftShader), `72` geometrias / `61` texturas, executando em `WebGL2 NodeBackend Fallback` na VM sem GPU (e WebGPU nativo em RTX 3060). Exige TSL `reflector()` no lugar de `Reflector.js`.
- **Desempenho 60 FPS @ 1080p na RTX 3060 6 GB:** `NÃO TESTADO` (VM sem GPU dedicada).

## 4. Recomendação Definitiva
Migrar a camada gráfica futura para **`Three.js WebGPURenderer + TSL`** (com *fallback* automático WebGL 2), adotando **`@dgreenheck/ez-tree` (MIT)** para árvores, grama instanciada em TSL, `GodraysNode` em pós-processamento (abandonando cones aditivos), `reflector()` TSL para poças, terreno DEM planar 2D, fotogrametria CC0 Poly Haven e compressão `Meshopt + KTX2`.
