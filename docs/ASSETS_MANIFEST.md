# Manifesto de Assets — A Ordem do Saber (Vertical Slice)

Todos os assets externos utilizados neste projeto possuem licença **CC0 1.0 Universal (Domínio Público)** obtidos via **Poly Haven**, e todos os modelos arquitetônicos, armas e personagens articulados gerados no **Blender 4.0.2** são originais do projeto.

## 1. Mapas HDRI e Texturas PBR (`assets/textures/`)
| Arquivo | Origem | Licença | Atribuição | Finalidade |
|---|---|---|---|---|
| `hdri_sunset.hdr` | Poly Haven (`belfast_sunset_puresky`, 1K) | CC0 1.0 | Poly Haven | Iluminação IBL e céu de fim de tarde |
| `cobblestone_{diff,nor,rough}.jpg` | Poly Haven (`cobblestone_02`, 1K) | CC0 1.0 | Poly Haven | Rua de paralelepípedos e piso da taverna |
| `stone_wall_{diff,nor,rough}.jpg` | Poly Haven (`mossy_stone_wall`, 1K) | CC0 1.0 | Poly Haven | Embasamento das casas, portão e paredes da taverna |
| `roof_tiles_{diff,nor,rough}.jpg` | Poly Haven (`clay_roof_tiles_02`, 1K) | CC0 1.0 | Poly Haven | Telhas individuais dos telhados medievais |
| `plaster_{diff,nor,rough}.jpg` | Poly Haven (`damaged_plaster`, 1K) | CC0 1.0 | Poly Haven | Reboco desgastado do segundo pavimento |
| `wood_planks_{diff,nor,rough}.jpg` | Poly Haven (`oak_wood_planks`, 1K) | CC0 1.0 | Poly Haven | Vigas de enxaimel, portas, postes e balcão |
| `bark_{diff,nor,rough}.jpg` | Poly Haven (`bark_brown_02`, 1K) | CC0 1.0 | Poly Haven | Cascas e detalhes naturais |
| `mud_{diff,nor,rough}.jpg` | Poly Haven (`brown_mud_02`, 1K) | CC0 1.0 | Poly Haven | Terreno natural ao redor da aldeia |
| `metal_{diff,nor,rough}.jpg` | Poly Haven (`metal_plate`, 1K) | CC0 1.0 | Poly Haven | Armaduras, ferragens do portão e metais |

## 2. Modelos 3D Externos CC0 (`assets/environments/` e `assets/buildings/`)
| Diretório / Arquivo | Origem | Licença | Atribuição | Finalidade |
|---|---|---|---|---|
| `assets/environments/barrel/wine_barrel_01_1k.gltf` | Poly Haven (`wine_barrel_01`) | CC0 1.0 | Poly Haven | Barris medievais na aldeia e taverna |
| `assets/environments/lantern/Lantern_01_1k.gltf` | Poly Haven (`Lantern_01`) | CC0 1.0 | Poly Haven | Lanternas de ferro nos postes da rua |
| `assets/environments/crate/wooden_crate_01_1k.gltf` | Poly Haven (`wooden_crate_01`) | CC0 1.0 | Poly Haven | Caixotes de suprimentos na vila |
| `assets/environments/chest/treasure_chest_1k.gltf` | Poly Haven (`treasure_chest`) | CC0 1.0 | Poly Haven | Baú junto à entrada da taverna |
| `assets/buildings/tavern_table/WoodenTable_01_1k.gltf` | Poly Haven (`WoodenTable_01`) | CC0 1.0 | Poly Haven | Mesas de madeira no interior da taverna |
| `assets/buildings/bookshelf/wooden_bookshelf_worn_1k.gltf` | Poly Haven (`wooden_bookshelf_worn`) | CC0 1.0 | Poly Haven | Estantes de códices jurídicos da taverna |
| `assets/buildings/books/book_encyclopedia_set_01_1k.gltf` | Poly Haven (`book_encyclopedia_set_01`) | CC0 1.0 | Poly Haven | Livros e códices sobre balcão e mesas |
| `assets/buildings/candleholders/brass_candleholders_1k.gltf` | Poly Haven (`brass_candleholders`) | CC0 1.0 | Poly Haven | Castiçais de latão nas mesas e balcão |
| `assets/buildings/chandelier/lantern_chandelier_01_1k.gltf` | Poly Haven (`lantern_chandelier_01`) | CC0 1.0 | Poly Haven | Lustre medieval central da taverna |

## 3. Modelos 3D Originais Gerados em Blender 4.0.2 (`tools/blender/`)
| Arquivo | Script Gerador | Licença | Tamanho Aprox. | Finalidade e Dependências |
|---|---|---|---|---|
| `assets/environments/medieval_tree.glb` | `tools/blender/build_foliage_and_rocks.py` | Original do Projeto | ~150 KB | Árvores otimizadas da aldeia e da Floresta da Privacidade |
| `assets/environments/medieval_rock.glb` | `tools/blender/build_foliage_and_rocks.py` | Original do Projeto | ~35 KB | Rochas naturais esculpidas nas bordas da estrada |
| `assets/buildings/medieval_house_a.glb` | `tools/blender/build_architecture_and_weapons.py` | Original do Projeto | ~715 KB | Casa medieval em enxaimel tipo A com telhas individuais e UV2 |
| `assets/buildings/medieval_house_b.glb` | `tools/blender/build_architecture_and_weapons.py` | Original do Projeto | ~645 KB | Casa medieval em enxaimel tipo B com telhas individuais e UV2 |
| `assets/buildings/taverna_codice.glb` | `tools/blender/build_architecture_and_weapons.py` | Original do Projeto | ~950 KB | Fachada da Taverna do Códice com placa de ferro e estandarte |
| `assets/buildings/portao_privacidade.glb` | `tools/blender/build_architecture_and_weapons.py` | Original do Projeto | ~157 KB | Portão fortificado com folhas animáveis (`GateDoorLeft/Right`) e `RuneSeal` |
| `assets/weapons/espada_iniciacao.glb` | `tools/blender/build_architecture_and_weapons.py` | Original do Projeto | ~41 KB | Espada nível 1 acoplada ao osso `Hand_R` |
| `assets/weapons/espada_conhecimento.glb` | `tools/blender/build_architecture_and_weapons.py` | Original do Projeto | ~76 KB | Espada evoluída nível 2 com guarda dourada e runas `#06B2B2` |
| `assets/weapons/escudo_iniciacao.glb` | `tools/blender/build_architecture_and_weapons.py` | Original do Projeto | ~36 KB | Escudo heráldico com balança `#06B2B2` acoplado a `Hand_L` |
| `assets/characters/base_xbot_mit.glb` | Three.js Official Examples / Mixamo (`Xbot.glb`) | MIT | ~2,86 MB | Base anatômica humanoide de 67 ossos e animações mocap (`Idle`/`Walk`/`Run`/`Agree`/`Sad`) |
| `assets/characters/guerreiro_ordem.glb` | `tools/blender/upgrade_characters_v3.py` (sobre `base_xbot_mit.glb`) | MIT / Original | ~2,51 MB | Personagem jogável anatômico (67 ossos, 14 animações, armadura e capa) |
| `assets/characters/sentinela_inimigo.glb` | `tools/blender/upgrade_characters_v3.py` (sobre `base_xbot_mit.glb`) | MIT / Original | ~2,50 MB | Inimigo articulado anatômico (67 ossos, 14 animações) |
| `assets/characters/mestre_aldric.glb` | `tools/blender/upgrade_characters_v3.py` (sobre `base_xbot_mit.glb`) | MIT / Original | ~2,26 MB | NPC Mestre Aldric anatômico (67 ossos, animações `Idle`/`Talk`) |
| `assets/buildings/hilltop_castle.glb` | `tools/blender/optimize_props.py` | Original do Projeto | ~13 KB | Castelo medieval distante na crista da montanha |
| `assets/environments/optimized/medieval_tree_lod{0,1,2}.glb` | `tools/blender/optimize_props.py` | Original do Projeto | 268 / 148 / 61 KB | 3 níveis de LOD para árvores com UV1 |
| `assets/environments/optimized/{barrel,crate,lantern,chest}_opt.glb` | `tools/blender/optimize_props.py` (decimados de Poly Haven CC0) | CC0 1.0 | 592 KB – 2,8 MB | Props otimizados em malha única para `InstancedMesh` |
| `assets/textures/{cobblestone,stone_wall,wood_planks,roof_tiles,plaster}_{diff,nor,rough}.jpg` | Poly Haven (2K `2048×2048`) | CC0 1.0 | ~2–5 MB/mapa | Texturas PBR 2K para superfícies principais |

## 4. Referências Artísticas e Áudio
| Recurso | Origem | Licença | Finalidade |
|---|---|---|---|
| `referencias/referencia_oficial_usuario.jpg` | Referência oficial fornecida pelo desenvolvedor | Direção Artística do Projeto | Referência visual principal da cena Hero Street Slice (`v4.0`) |
| `referencias/{vila_iniciacao,taverna_interior,guerreiro_ordem_saber}_concept.jpg` | Geradas para direção artística inicial do projeto | Original do Projeto | Direção visual complementar |
| Áudio (`src/audio/AudioManager.ts`) | Síntese procedural via Web Audio API | Original do Projeto | Música modal medieval, passos, aço, escudo, porta e fanfarra |

## 5. Reconstrução Artística `v4.0` — Hero Street Slice (CC0 1.0)
Todos os modelos abaixo substituíram os assets procedurais e o manequim Xbot em `v4.0`, passando por validação individual em Blender Cycles (`tools/blender/inspect_hero_assets.py`) e normalização de escala/aterramento (`tools/blender/prepare_hero_slice_v4.py`).

| Arquivo | Origem | Licença | Tamanho Aprox. | Finalidade |
|---|---|---|---|---|
| `assets/characters/guerreiro_ordem.glb` | `mintdotgg/free-3d-models` (`warrior_knight.glb`) refinado em Blender | CC0 1.0 | ~2,07 MB | Protagonista cavaleiro medieval em cota de malha, rosto humano, espada e escudo (zero T-pose) |
| `assets/characters/sentinela_inimigo.glb` | `mintdotgg/free-3d-models` (`enemy_knight.glb`) refinado em Blender | CC0 1.0 | ~1,74 MB | Inimigo cavaleiro em armadura completa de placas (pedestal removido, botas preservadas) |
| `assets/characters/mestre_aldric.glb` | `mintdotgg/free-3d-models` (`npc_innkeeper.glb`) refinado em Blender | CC0 1.0 | ~1,34 MB | NPC Mestre Aldric (taverneiro barbado com avental e caneca) |
| `assets/hero_v4/tavern_ready.glb` | `mintdotgg/free-3d-models` (`tavern_hero.glb`) | CC0 1.0 | ~3,27 MB | Taverna do Saber em pedra esculpida, enxaimel e arco de madeira (9,80 m) |
| `assets/hero_v4/house1_ready.glb` | `mintdotgg/free-3d-models` (`house_hero_1.glb`) | CC0 1.0 | ~2,85 MB | Casa medieval em enxaimel e alvenaria esculpida (9,20 m) |
| `assets/hero_v4/house2_ready.glb` | `mintdotgg/free-3d-models` (`house_hero_2.glb`) | CC0 1.0 | ~1,97 MB | Forja medieval aberta com lareira acesa e bigorna (6,20 m) |
| `assets/hero_v4/gatehouse_ready.glb` | `mintdotgg/free-3d-models` (`gatehouse_hero.glb`) | CC0 1.0 | ~2,83 MB | Portão fortificado com torres cilíndricas ameadas e grade de ferro (12,50 m) |
| `assets/hero_v4/cart_ready.glb` | `mintdotgg/free-3d-models` (`wooden_cart.glb`) | CC0 1.0 | ~2,42 MB | Carroça medieval de madeira (2,50 m) |
| `assets/hero_v4/hero_tree_ph.glb` | Poly Haven (`island_tree_02`, decimada em Blender) | CC0 1.0 | ~6,40 MB | Árvore retorcida fotorrealista com folhas fotográficas |
| `assets/hero_v4/ph_rocks/rock_moss_set_01_1k.gltf` | Poly Haven (`rock_moss_set_01`) | CC0 1.0 | ~1,47 MB | Conjunto fotogramétrico de rochas com musgo |
| `assets/hero_v4/ph_grass/grass_medium_01_1k.gltf` | Poly Haven (`grass_medium_01`) | CC0 1.0 | ~1,03 MB | Tufos de grama natural nas bordas do calçamento |
| `assets/hero_v4/ph_fern/fern_02_1k.gltf` | Poly Haven (`fern_02`) | CC0 1.0 | ~183 KB | Samambaias fotogramétricas |
| `assets/hero_v4/ph_bucket/wooden_bucket_01_1k.gltf` | Poly Haven (`wooden_bucket_01`) | CC0 1.0 | ~162 KB | Balde medieval de madeira junto à taverna |
| `assets/hero_v4/cobble_street_3d.glb` | `tools/blender/prepare_hero_slice_v4.py` + Poly Haven 2K PBR | Original / CC0 1.0 | ~253 KB | Malha 3D deslocada de paralelepípedos com abaulamento e trilhos de carroça |
| `assets/hero_v4/alpine_vista.glb` | `tools/blender/build_v41_environment_assets.py` | Original do Projeto | ~163 KB | Cordilheira alpina 360° com ruído multifractal e colinas arborizadas envolvendo o horizonte |

## 6. Refinamento Cinematográfico `v4.1` — Hero Street Slice (CC0 1.0 + Blender Rigging)
| Arquivo | Origem | Licença | Tamanho Aprox. | Finalidade |
|---|---|---|---|---|
| `assets/textures/hdri_sunset.hdr` | Poly Haven (`kloppenheim_06_puresky`, 2K) | CC0 1.0 | ~4,33 MB | HDRI oficial de fim de tarde (luz quente × sombras frias) |
| `assets/textures/ordem_crimson_cloak_emblem.png` | Gerada pelo projeto (`1024×1024`) | Original do Projeto | ~510 KB | Textura de lã carmesim com borda dourada e Brasão da Balança da Ordem do Saber |
| `assets/characters/guerreiro_ordem.glb` | `warrior_knight.glb` (CC0) + rigging 22 ossos + capa esculpida (`build_hero_warrior_v41.py`) | CC0 1.0 / Original | ~3,61 MB | Protagonista articulado em aço escurecido, capa carmesim dinâmica (3 ossos), 11 animações |
| `assets/hero_v4/citadel_castle_v41.glb` | `tools/blender/build_v41_environment_assets.py` + Poly Haven 2K PBR | Original / CC0 1.0 | ~21,8 MB | Cidadela medieval multi-torres com telhados cônicos, ameias, janelas iluminadas e estandartes |
| `assets/hero_v4/hero_pine_ph.glb` | Poly Haven (`fir_sapling_medium`, tronco único centralizado e decimado em Blender) | CC0 1.0 | ~4,79 MB | Conífera alpina fotogramétrica para floresta de contorno |
| `assets/hero_v4/ph_flowers/flower_heliophila_1k.gltf` | Poly Haven (`flower_heliophila`) | CC0 1.0 | ~3,8 MB | Flores silvestres violeta junto à Taverna do Saber e meio-fio |
| `assets/hero_v4/tavern_ivy_v41.glb` | `tools/blender/upgrade_v42_assets.py` (alpha-cards botânicos naturalistas) | Original do Projeto | ~90 KB | Trepadeiras botânicas 3D com folhas trilobadas e flores lavanda na fachada |
| `assets/hero_v4/stone_wall_section.glb` | `tools/blender/build_v41_environment_assets.py` + Poly Haven 2K PBR | Original / CC0 1.0 | ~12,1 MB | Muros medievais de pedra (`InstancedMesh`) fechando o perímetro |

## 7. Realismo Cinematográfico e Consistência Artística `v4.2`
| Arquivo | Origem | Licença | Tamanho Aprox. | Finalidade |
|---|---|---|---|---|
| `assets/textures/naturalistic_ivy_atlas.png` | Atlas RGBA `512×512` gerado pelo projeto | Original do Projeto | ~180 KB | Folhas trilobadas de hera e flores lavanda em alpha-cards naturalistas |
| `assets/textures/armor_wear_rough.png` | Mapa de rugosidade `512×512` gerado pelo projeto | Original do Projeto | ~95 KB | Desgaste, arranhões e variação metálica na armadura escura do protagonista |
| `assets/hero_v4/gatehouse_banner_v42.glb` | `tools/blender/upgrade_v42_assets.py` | Original do Projeto | ~45 KB | Estandartes carmesim da Ordem do Saber nas torres frontais do portão |
| `assets/hero_v4/hay_bale_v42.glb` | `tools/blender/upgrade_v42_assets.py` | Original do Projeto | ~10 KB | Fardos de feno (`InstancedMesh`) junto à carroça medieval |



