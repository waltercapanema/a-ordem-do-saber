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
| `referencias/{vila_iniciacao,taverna_interior,guerreiro_ordem_saber}_concept.jpg` | Geradas para direção artística do projeto | Original do Projeto | Direção visual e validação de screenshots |
| Áudio (`src/audio/AudioManager.ts`) | Síntese procedural via Web Audio API | Original do Projeto | Música modal medieval, passos, aço, escudo, porta e fanfarra |
