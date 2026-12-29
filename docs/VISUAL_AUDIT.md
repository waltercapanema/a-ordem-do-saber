# Auditoria Visual Baseada em Evidências — A Ordem do Saber

## 1. Diagnóstico Inicial (`v1.0-baseline` vs. Referências em `referencias/`)
A captura automatizada via **Playwright** (`tests/capture_visual_audit.py --phase before`) em `1280×720` (WebGL 2) revelou os seguintes pontos críticos abaixo da direção artística:

| Categoria | Problema Identificado na Baseline (`v1.0-baseline`) | Ação Corretiva (`v2.0-afterlight`) |
|---|---|---|
| **Iluminação / GI** | Iluminação externa plana, sem contraste quente/frio nem oclusão ambiental nas juntas arquitetônicas | Implementar **Método Afterlight**: lightmaps baked no Blender Cycles (UV2) + `THREE.LightProbe` + contraste solar quente (`#FFA95A`) × sombras frias (`#3C5478`) |
| **Câmera da Taverna** | `cam04_tavern_interior.png` mostrou o céu/inimigos pois a câmera fazia lerp de 90m em vez de cortar ao entrar | Snap imediato da câmera ao entrar na taverna (`snap=true` em `setPreset('DIALOGUE')`) |
| **Montanhas e Vegetação** | Montanhas feitas de `ConeGeometry` piramidais e árvores com aspecto de icosaedros facetados | Gerar cordilheira esculpida e deslocada no Blender (`mountain_range.glb`), árvores ramificadas com folhagem densa e orgânica, trepadeiras nas fachadas e tufos de grama (`InstancedMesh`) |
| **Poças e Bordas da Rua** | Poças ovais com borda recortada artificialmente e transição reta entre paralelepípedos e lama | Máscara orgânica com transparência suave nas bordas das poças, distorção sutil de água/Fresnel, meios-fios de pedra (`InstancedMesh`) e decals de sujeira/musgo |
| **Personagens e Armas** | Guerreiro voltado para trás no spawn, silhueta simplificada e espada/escudo deslocados do punho | Reconstruir anatomia e armadura esculpida em camadas no Blender, corrigir orientação frontal (`+Z`) e encaixe exato da empunhadura em `Hand_R` e escudo em `Hand_L` |
| **Atmosfera** | Ausência de raios crepusculares, fumaça de chaminé, partículas de poeira e halos nas lanternas | Criar `AtmosphereSystem.ts` com God Rays volumétricos seletivos, fumaça nas chaminés, poeira dourada, brasas na taverna, halos de lanternas e balanço sutil pelo vento |
| **Desempenho (Baseline)** | **848 draw calls / 1.72M triângulos** na rua principal | Consolidar props repetidos em `InstancedMesh`, otimizar geometria e criar 3 perfis gráficos (`Desempenho`, `Equilibrado`, `Cinematográfico`) + toggles A/B |

## 2. Verificação de Ferramentas (Seção 2)
- **Blender 4.0.2**: instalado e operacional em modo headless para modelagem, rigging, UV2 e baking Cycles (Afterlight).
- **Poly Haven (CC0)**: operacional; texturas PBR reais, HDRI de pôr do sol e móveis/props medievais integrados.
- **Playwright + Google Chrome**: operacional para capturas reais WebGL 2 e coleta de métricas.
- **Ferramentas não disponíveis nesta VM headless (sem GPU NVIDIA/VRAM local)**: `TRELLIS.2`, `Infinigen`, `Kimodo`, `MPFB 2` (addon interativo) e acesso externo ao link `smart3lab.com` (bloqueado/requer acesso). Conforme diretriz da Seção 2, adotamos o pipeline equivalente tecnicamente viável em **Blender 4.0 Python + Cycles + Poly Haven CC0 + Three.js WebGL 2 + Playwright**.
