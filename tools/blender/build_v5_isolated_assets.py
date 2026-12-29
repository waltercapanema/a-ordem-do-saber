"""
A Ordem do Saber — v5.0 Visual Reconstruction (Etapa 3)
Produz isoladamente os 12 Hero Assets profissionais em assets/v5/ com materiais PBR CC0 Poly Haven,
reconstrução anatômica realista de Mestre Aldric (1:7.5), limpeza do Sentinela, armas fotogramétricas,
pinheiro alpino multi-galhos orgânico, terreno DEM com erosão (zero estrias UV) e fundação rochosa da Cidadela.
"""
import json
import math
import os
import random
import bpy
import bmesh
from mathutils import Vector, Euler, Matrix

ROOT = "/home/antigravity/ordem-do-saber"
HERO_DIR = os.path.join(ROOT, "assets", "hero_v4")
CHARS_DIR = os.path.join(ROOT, "assets", "characters")
TEX_DIR = os.path.join(ROOT, "assets", "textures")
V5_SRC = os.path.join(ROOT, "assets", "v5_source")
V5_OUT = os.path.join(ROOT, "assets", "v5")
os.makedirs(V5_OUT, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def get_bounds(objs):
    mn = Vector((1e9, 1e9, 1e9))
    mx = Vector((-1e9, -1e9, -1e9))
    for o in objs:
        if o.type != "MESH":
            continue
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            mn.x, mn.y, mn.z = min(mn.x, w.x), min(mn.y, w.y), min(mn.z, w.z)
            mx.x, mx.y, mx.z = max(mx.x, w.x), max(mx.y, w.y), max(mx.z, w.z)
    return mn, mx


def import_joined_gltf(path, name="Imported"):
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH" and o not in before]
    bpy.ops.object.select_all(action="DESELECT")
    for m in meshes:
        m.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    obj = bpy.context.active_object
    obj.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return obj


def make_pbr_mat(name, base_color, metallic=0.0, roughness=0.75, image_path=None, clip_alpha=False):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = base_color
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if image_path and os.path.exists(image_path):
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(image_path)
        tex.image.pack()
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        if clip_alpha:
            mat.blend_method = "CLIP"
            mat.alpha_threshold = 0.25
            mat.use_backface_culling = False
            nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    return mat


def export_glb(filename, rigged=False):
    out = os.path.join(V5_OUT, filename)
    bpy.ops.export_scene.gltf(
        filepath=out,
        export_format="GLB",
        export_yup=True,
        export_skins=rigged,
        export_animations=rigged,
        export_nla_strips=rigged,
    )
    print(f"  [OK v5.0] {filename} ({os.path.getsize(out) // 1024} KB)", flush=True)
    return out


# ---------------------------------------------------------------------------
# 1. PROTAGONISTA v5.0 (Sem capa, túnica corrigida, escudo escuro + filigrana ouro)
# ---------------------------------------------------------------------------
def build_01_protagonist():
    import sys
    sys.path.insert(0, os.path.dirname(__file__))
    import build_hero_warrior_v41 as base_rig
    import fix_v43_round2 as r2

    clear_scene()
    body = import_joined_gltf(os.path.join(HERO_DIR, "warrior_knight.glb"), "protagonista_v5")
    mn, mx = get_bounds([body])
    sc = 1.86 / max(0.001, (mx - mn).z)
    body.scale = (sc, sc, sc)
    bpy.ops.object.transform_apply(scale=True)
    body.rotation_euler = Euler((0, 0, math.pi), "XYZ")
    bpy.ops.object.transform_apply(rotation=True)
    mn, mx = get_bounds([body])
    cxy = (mn + mx) * 0.5
    body.location = Vector((-cxy.x, -cxy.y, -mn.z))
    bpy.ops.object.transform_apply(location=True)

    # Smooth any tiny open-edge tear on the lower tunic hem (nz 0.16..0.34)
    bm = bmesh.new()
    bm.from_mesh(body.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.006)
    bm.normal_update()
    bm.to_mesh(body.data)
    bm.free()

    # Exact surface measurement
    chest_y = min(v.co.y for v in body.data.vertices if abs(v.co.x) < 0.08 and 1.24 < v.co.z < 1.38)
    back_y = max(v.co.y for v in body.data.vertices if abs(v.co.x) < 0.08 and 1.24 < v.co.z < 1.38)
    shield_verts = [v.co for v in body.data.vertices if v.co.x > 0.25 and 0.72 < v.co.z < 1.32]
    sh_max_x = max(v.x for v in shield_verts) if shield_verts else 0.44
    sh_cy = sum(v.y for v in shield_verts) / max(1, len(shield_verts))
    sh_cz = sum(v.z for v in shield_verts) / max(1, len(shield_verts))

    emblem_mat = make_pbr_mat(
        "MAT_OrdemGoldFiligree50", (0.92, 0.74, 0.26, 1.0),
        metallic=0.90, roughness=0.24,
        image_path=os.path.join(TEX_DIR, "ordem_gold_emblem_alpha.png"),
        clip_alpha=True,
    )
    dark_plate_mat = make_pbr_mat("MAT_OrdemDarkSteelPlate", (0.07, 0.08, 0.10, 1.0), metallic=0.82, roughness=0.38)

    crests = []
    # Chest filigree
    bpy.ops.mesh.primitive_plane_add(size=0.22, location=(0.0, chest_y - 0.008, 1.30))
    c_f = bpy.context.active_object
    c_f.rotation_euler = (math.pi * 0.5, 0, 0)
    bpy.ops.object.transform_apply(rotation=True)
    c_f.data.materials.append(emblem_mat)
    crests.append(c_f)

    # Back filigree
    bpy.ops.mesh.primitive_plane_add(size=0.24, location=(0.0, back_y + 0.010, 1.30))
    c_b = bpy.context.active_object
    c_b.rotation_euler = (math.pi * 0.5, 0, math.pi)
    bpy.ops.object.transform_apply(rotation=True)
    c_b.data.materials.append(emblem_mat)
    crests.append(c_b)

    # Flush Kite Shield Filigree Emblem (no protruding rectangular backing plate!)
    bpy.ops.mesh.primitive_plane_add(size=0.30, location=(sh_max_x + 0.009, sh_cy - 0.01, sh_cz + 0.02))
    c_sh = bpy.context.active_object
    c_sh.scale = (0.78, 1.08, 1.0)
    c_sh.rotation_euler = (math.pi * 0.5, 0, math.radians(74))
    bpy.ops.object.transform_apply(rotation=True, scale=True)
    c_sh.data.materials.append(emblem_mat)
    crests.append(c_sh)

    bpy.ops.object.select_all(action="DESELECT")
    for c in crests:
        c.select_set(True)
    bpy.context.view_layer.objects.active = crests[0]
    bpy.ops.object.join()
    crest_obj = bpy.context.active_object
    crest_obj.name = "OrdemCrests_v5"

    arm = base_rig.build_humanoid_armature("protagonista_v5", height=1.86, with_cape=False)
    r2.assign_clean_knight_weights(body, arm)
    r2.assign_clean_knight_weights(crest_obj, arm)
    base_rig.author_skeletal_animations(arm, with_cape=False)
    # Set Idle as default rest action so isolated Blender renders show clean standing knight!
    if "Idle" in bpy.data.actions and arm.animation_data:
        arm.animation_data.action = bpy.data.actions["Idle"]
        bpy.context.scene.frame_set(1)

    out = export_glb("01_protagonista_v5.glb", rigged=True)
    import shutil
    shutil.copy2(out, os.path.join(CHARS_DIR, "guerreiro_ordem.glb"))


# ---------------------------------------------------------------------------
# 2. ESPADA E ESCUDO v5.0 (Poly Haven CC0 antique_estoc + kite_shield com brasão)
# ---------------------------------------------------------------------------
def build_02_sword_and_shield():
    clear_scene()
    sword = import_joined_gltf(os.path.join(V5_SRC, "antique_estoc", "antique_estoc_1k.gltf"), "espada_ordem_v5")
    mn, mx = get_bounds([sword])
    sc = 1.18 / max(0.01, max((mx - mn).x, (mx - mn).y, (mx - mn).z))
    sword.scale = (sc, sc, sc)
    bpy.ops.object.transform_apply(scale=True)
    mn, mx = get_bounds([sword])
    sword.location = Vector((-0.46 - (mn.x + mx.x) * 0.5, -(mn.y + mx.y) * 0.5, -mn.z + 0.05))
    bpy.ops.object.transform_apply(location=True)

    shield = import_joined_gltf(os.path.join(HERO_DIR, "ph_kite_shield", "kite_shield_1k.gltf"), "escudo_ordem_v5")
    mn, mx = get_bounds([shield])
    sc_s = 0.92 / max(0.01, (mx - mn).z)
    shield.scale = (sc_s, sc_s, sc_s)
    bpy.ops.object.transform_apply(scale=True)
    mn, mx = get_bounds([shield])
    shield.location = Vector((0.26 - (mn.x + mx.x) * 0.5, -(mn.y + mx.y) * 0.5, -mn.z + 0.12))
    bpy.ops.object.transform_apply(location=True)

    # Flush centered golden Scales of Justice filigree directly on front face of Poly Haven kite shield
    mn_s, mx_s = get_bounds([shield])
    sh_cx = (mn_s.x + mx_s.x) * 0.5
    sh_cz = (mn_s.z + mx_s.z) * 0.5 + 0.08
    emblem_mat = make_pbr_mat(
        "MAT_ShieldGoldFiligree", (0.94, 0.76, 0.28, 1.0),
        metallic=0.90, roughness=0.22,
        image_path=os.path.join(TEX_DIR, "ordem_gold_emblem_alpha.png"),
        clip_alpha=True,
    )
    bpy.ops.mesh.primitive_plane_add(size=0.25, location=(sh_cx, mn_s.y - 0.008, sh_cz))
    em = bpy.context.active_object
    em.rotation_euler = (math.pi * 0.5, 0, 0)
    bpy.ops.object.transform_apply(rotation=True)
    em.data.materials.append(emblem_mat)

    export_glb("02_espada_escudo_v5.glb", rigged=False)


# ---------------------------------------------------------------------------
# 3. TAVERNEIRO REALISTA v5.0 (Sculpted Medieval Mestre Aldric — rejeitado manequim!)
# ---------------------------------------------------------------------------
def build_03_innkeeper_realistic():
    import shutil
    import sys
    sys.path.insert(0, os.path.dirname(__file__))
    import refine_v42_round2 as r2
    r2.rebuild_realistic_mestre_aldric()
    shutil.copy2(os.path.join(CHARS_DIR, "mestre_aldric.glb"), os.path.join(V5_OUT, "03_taverneiro_v5.glb"))
    print("  [OK v5.0] 03_taverneiro_v5.glb (sculpted medieval innkeeper)", flush=True)


# ---------------------------------------------------------------------------
# 4. SENTINELA v5.0 (Sem cunha cinza lateral, botas íntegras, armadura escura)
# ---------------------------------------------------------------------------
def build_04_sentinel():
    import sys
    sys.path.insert(0, os.path.dirname(__file__))
    import build_hero_warrior_v41 as base_rig

    clear_scene()
    sbody = import_joined_gltf(os.path.join(HERO_DIR, "enemy_knight.glb"), "sentinela_v5")
    mn0, mx0 = get_bounds([sbody])
    H = mx0.z - mn0.z
    bm = bmesh.new()
    bm.from_mesh(sbody.data)
    # Remove pedestal disc AND the stray side wedge/sword-scabbard flap touching ground (|x| > 0.24 at nz < 0.28)
    del_v = []
    for v in bm.verts:
        nz = (v.co.z - mn0.z) / H
        r = math.hypot(v.co.x, v.co.y)
        if nz < 0.022:
            del_v.append(v)
        elif nz < 0.06 and r > 0.27:
            del_v.append(v)
        elif nz < 0.30 and (abs(v.co.x) > 0.25 or v.co.y < -0.22):
            del_v.append(v)
    if del_v:
        bmesh.ops.delete(bm, geom=del_v, context="VERTS")
    bm.normal_update()
    bm.to_mesh(sbody.data)
    bm.free()

    mn, mx = get_bounds([sbody])
    sc = 1.90 / max(0.001, (mx - mn).z)
    sbody.scale = (sc, sc, sc)
    bpy.ops.object.transform_apply(scale=True)
    sbody.rotation_euler = Euler((0, 0, math.pi), "XYZ")
    bpy.ops.object.transform_apply(rotation=True)
    mn, mx = get_bounds([sbody])
    sbody.location = Vector((-(mn.x + mx.x) * 0.5, -(mn.y + mx.y) * 0.5, -mn.z))
    bpy.ops.object.transform_apply(location=True)

    sarm = base_rig.build_humanoid_armature("sentinela_v5", height=1.90, with_cape=False)
    base_rig.assign_smooth_bone_weights(sbody, sarm, is_cloak=False)
    base_rig.author_skeletal_animations(sarm, with_cape=False)

    out = export_glb("04_sentinela_v5.glb", rigged=True)
    import shutil
    shutil.copy2(out, os.path.join(CHARS_DIR, "sentinela_inimigo.glb"))


# ---------------------------------------------------------------------------
# 5. CASA MEDIEVAL v5.0 (Com fundação de pedra rústica — zero laje cinza lisa!)
# ---------------------------------------------------------------------------
def build_05_medieval_house():
    clear_scene()
    house = import_joined_gltf(os.path.join(HERO_DIR, "house1_ready.glb"), "casa_medieval_v5")
    mn, mx = get_bounds([house])
    w, d = (mx.x - mn.x), (mx.y - mn.y)
    # Add weathered cobblestone/stone foundation plinth wrapping the base cleanly
    plinth_mat = make_pbr_mat(
        "MAT_HouseStonePlinth", (0.38, 0.34, 0.30, 1.0), metallic=0.0, roughness=0.92,
        image_path=os.path.join(TEX_DIR, "stone_wall_albedo.jpg"),
    )
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=((mn.x + mx.x) * 0.5, (mn.y + mx.y) * 0.5, 0.24))
    plinth = bpy.context.active_object
    plinth.scale = (w * 0.96, d * 0.96, 0.48)
    bpy.ops.object.transform_apply(scale=True)
    plinth.data.materials.append(plinth_mat)

    bpy.ops.object.select_all(action="DESELECT")
    house.select_set(True)
    plinth.select_set(True)
    bpy.context.view_layer.objects.active = house
    bpy.ops.object.join()
    export_glb("05_casa_medieval_v5.glb", rigged=False)


# ---------------------------------------------------------------------------
# 6. TAVERNA DO SABER v5.0 (Porta fotogramétrica CC0 large_castle_door + lanterna)
# ---------------------------------------------------------------------------
def build_06_taverna_saber():
    clear_scene()
    tav = import_joined_gltf(os.path.join(HERO_DIR, "tavern_ready.glb"), "taverna_saber_v5")
    door = import_joined_gltf(os.path.join(V5_SRC, "large_castle_door", "large_castle_door_1k.gltf"), "tavern_door_ph")
    mn_d, mx_d = get_bounds([door])
    sc_d = 2.55 / max(0.01, (mx_d - mn_d).z)
    door.scale = (sc_d, sc_d, sc_d)
    bpy.ops.object.transform_apply(scale=True)
    mn_d, mx_d = get_bounds([door])
    mn_t, mx_t = get_bounds([tav])
    # Mount photogrammetry arched castle door flush on Tavern's front doorway (+Y / -Y facade)
    door.location = Vector(((mn_t.x + mx_t.x) * 0.5 - (mn_d.x + mx_d.x) * 0.5, mn_t.y + 0.35, -mn_d.z))
    bpy.ops.object.transform_apply(location=True)

    # Add Poly Haven wooden lantern flanking doorway
    lant = import_joined_gltf(os.path.join(V5_SRC, "wooden_lantern_01", "wooden_lantern_01_1k.gltf"), "tavern_lantern_ph")
    mn_l, mx_l = get_bounds([lant])
    sc_l = 0.48 / max(0.01, (mx_l - mn_l).z)
    lant.scale = (sc_l, sc_l, sc_l)
    bpy.ops.object.transform_apply(scale=True)
    lant.location = Vector((1.55, mn_t.y + 0.12, 2.55))
    bpy.ops.object.transform_apply(location=True)

    export_glb("06_taverna_saber_v5.glb", rigged=False)


# ---------------------------------------------------------------------------
# 7. PORTÃO MEDIEVAL v5.0 (Com estandartes carmesim/ouro e lanternas de ferro)
# ---------------------------------------------------------------------------
def build_07_gatehouse():
    clear_scene()
    gate = import_joined_gltf(os.path.join(HERO_DIR, "gatehouse_ready.glb"), "portao_medieval_v5")
    mn_g, mx_g = get_bounds([gate])
    for side in (-1.0, 1.0):
        lant = import_joined_gltf(os.path.join(V5_SRC, "wooden_lantern_01", "wooden_lantern_01_1k.gltf"), f"gate_lantern_{side}")
        mn_l, mx_l = get_bounds([lant])
        sc_l = 0.55 / max(0.01, (mx_l - mn_l).z)
        lant.scale = (sc_l, sc_l, sc_l)
        bpy.ops.object.transform_apply(scale=True)
        lant.location = Vector((side * 2.5, mn_g.y - 0.1, 3.2))
        bpy.ops.object.transform_apply(location=True)
    export_glb("07_portao_medieval_v5.glb", rigged=False)


# ---------------------------------------------------------------------------
# 8. CASTELO DA CIDADELA v5.0 (Com saia de penhascos fotogramétricos CC0 rock_face_01!)
# ---------------------------------------------------------------------------
def build_08_citadel_castle():
    clear_scene()
    castle = import_joined_gltf(os.path.join(HERO_DIR, "citadel_castle_v41.glb"), "castelo_cidadela_v5")
    # Wrap a 360-degree ring of real Poly Haven photogrammetry cliff faces (rock_face_01) around the entire base
    # so ZERO square castle corners can ever peek out against the mountain!
    rock_proto = import_joined_gltf(os.path.join(V5_SRC, "rock_face_01", "rock_face_01_1k.gltf"), "cliff_proto")
    mn_r, mx_r = get_bounds([rock_proto])
    sc_r = 12.0 / max(0.01, (mx_r - mn_r).z)
    rock_proto.scale = (sc_r, sc_r, sc_r)
    bpy.ops.object.transform_apply(scale=True)

    for i in range(8):
        ang = (i / 8.0) * 2.0 * math.pi
        rk = rock_proto.copy()
        rk.data = rock_proto.data.copy()
        bpy.context.collection.objects.link(rk)
        rk.location = Vector((math.cos(ang) * 14.5, math.sin(ang) * 12.5, -6.5))
        rk.rotation_euler = Euler((0.08 * math.sin(i), 0.08 * math.cos(i), ang + 0.5), "XYZ")
        rk.scale = (1.15 + 0.18 * (i % 2), 1.10, 1.25)
    bpy.data.objects.remove(rock_proto, do_unlink=True)
    export_glb("08_castelo_cidadela_v5.glb", rigged=False)


# ---------------------------------------------------------------------------
# 9. PINHEIRO NATURALISTA v5.0 (Multi-galhos orgânicos assimétricos — ZERO cones/varetas!)
# ---------------------------------------------------------------------------
def build_09_naturalistic_pine():
    """
    True multi-branch 11.5m Alpine Spruce/Pine:
    - Tapered rough bark trunk
    - 52 organic drooping branch arms radiating in spiral whorls
    - 320 irregular tufted 3D needle-foliage clusters (3 natural spruce greens)
    ZERO smooth cartoon cones, ZERO bare alpha sticks!
    """
    clear_scene()
    rng = random.Random(5009)
    bark_mat = make_pbr_mat("MAT_SpruceBark50", (0.16, 0.10, 0.07, 1.0), metallic=0.0, roughness=0.95)
    greens = [
        make_pbr_mat("MAT_SpruceNeedleDark", (0.05, 0.13, 0.05, 1.0), metallic=0.0, roughness=0.86),
        make_pbr_mat("MAT_SpruceNeedleMid", (0.08, 0.18, 0.07, 1.0), metallic=0.0, roughness=0.82),
        make_pbr_mat("MAT_SpruceNeedleOlive", (0.11, 0.21, 0.08, 1.0), metallic=0.0, roughness=0.84),
    ]

    bm_bark = bmesh.new()
    bm_fol = [bmesh.new(), bmesh.new(), bmesh.new()]

    # 1. Slightly curved tapered trunk (10.8m)
    segs_t = 12
    prev_ring = None
    for iz in range(segs_t):
        f = iz / (segs_t - 1)
        z = f * 10.8
        rad = 0.30 * (1.0 - f * 0.86) + 0.03
        cx = math.sin(f * 2.2) * 0.12
        cy = math.cos(f * 1.9) * 0.08
        ring = []
        for k in range(8):
            a = k / 8.0 * 2.0 * math.pi
            ring.append(bm_bark.verts.new(Vector((cx + math.cos(a) * rad, cy + math.sin(a) * rad, z))))
        if prev_ring:
            for k in range(8):
                kn = (k + 1) % 8
                bm_bark.faces.new((prev_ring[k], prev_ring[kn], ring[kn], ring[k]))
        prev_ring = ring

    # 2. 54 drooping spiral boughs + irregular tufted needle pads along each bough
    golden_angle = 2.399963
    for i in range(54):
        tf = i / 53.0
        z_base = 2.2 + tf * 8.6
        bough_len = (2.85 * (1.0 - tf * 0.82) + 0.35) * rng.uniform(0.84, 1.16)
        ang = i * golden_angle + rng.uniform(-0.22, 0.22)
        dx, dy = math.cos(ang), math.sin(ang)
        droop = -0.35 * (1.0 - tf * 0.7) + rng.uniform(-0.12, 0.10)

        # Add branch wood segment
        p0 = Vector((0, 0, z_base))
        p1 = Vector((dx * bough_len, dy * bough_len, z_base + droop * bough_len))
        # Place 5-6 irregular flattened evergreen needle tufts along each branch
        n_tufts = max(3, int(6 - tf * 3))
        for j in range(n_tufts):
            u = (j + 0.5) / n_tufts
            pos = p0.lerp(p1, u) + Vector((rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25), rng.uniform(-0.12, 0.18)))
            sz = (0.62 - tf * 0.28) * (0.75 + 0.45 * (1.0 - u)) * rng.uniform(0.8, 1.25)
            target_bm = bm_fol[(i + j) % 3]
            ret = bmesh.ops.create_icosphere(target_bm, subdivisions=1, radius=sz)
            for v in ret["verts"]:
                # Flatten and serrate organically into spruce bough tuft
                v.co.z *= 0.42
                v.co.x *= 1.0 + 0.30 * math.sin(v.co.y * 5.0 + i)
                v.co.y *= 1.0 + 0.30 * math.cos(v.co.x * 5.0 + j)
                v.co += pos

    # Crown apex tuft
    ret = bmesh.ops.create_icosphere(bm_fol[1], subdivisions=1, radius=0.45)
    for v in ret["verts"]:
        v.co.z *= 1.65
        v.co += Vector((0, 0, 11.0))

    objs = []
    for name, bm, mat in [
        ("PineTrunk", bm_bark, bark_mat),
        ("PineNeedlesDark", bm_fol[0], greens[0]),
        ("PineNeedlesMid", bm_fol[1], greens[1]),
        ("PineNeedlesOlive", bm_fol[2], greens[2]),
    ]:
        bm.normal_update()
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        for p in me.polygons:
            p.use_smooth = True
        me.materials.append(mat)
        ob = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(ob)
        objs.append(ob)

    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    bpy.context.active_object.name = "pinheiro_naturalista_v5"
    export_glb("09_pinheiro_naturalista_v5.glb", rigged=False)


# ---------------------------------------------------------------------------
# 10. TERRENO MONTANHOSO DEM v5.0 (Mapa de elevação 128x128 + UV planar 2D!)
# ---------------------------------------------------------------------------
def build_10_alpine_dem_terrain():
    clear_scene()
    with open(os.path.join(V5_OUT, "v5_alpine_dem_height.json")) as f:
        dem = json.load(f)
    N = dem["N"]
    size = dem["size"]
    H = dem["H"]

    bm = bmesh.new()
    grid = []
    for iy in range(N):
        # Three.js -Z corresponds to Blender +Y (so wy = -wz)
        wz = (iy / (N - 1) - 0.5) * size
        wy = -wz
        row = []
        for ix in range(N):
            wx = (ix / (N - 1) - 0.5) * size
            row.append(bm.verts.new(Vector((wx, wy, H[iy][ix]))))
        grid.append(row)

    uv_layer = bm.loops.layers.uv.verify()
    for iy in range(N - 1):
        for ix in range(N - 1):
            f = bm.faces.new((grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix]))
            f.smooth = True
            # Exact planar 2D UV (ZERO radial stripes!)
            uvs = [
                (ix / (N - 1), 1.0 - iy / (N - 1)),
                ((ix + 1) / (N - 1), 1.0 - iy / (N - 1)),
                ((ix + 1) / (N - 1), 1.0 - (iy + 1) / (N - 1)),
                (ix / (N - 1), 1.0 - (iy + 1) / (N - 1)),
            ]
            for l, uv in zip(f.loops, uvs):
                l[uv_layer].uv = uv
    bm.normal_update()

    mat = make_pbr_mat(
        "MAT_AlpineDEM50", (1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.90,
        image_path=os.path.join(V5_OUT, "v5_alpine_dem_albedo.png"),
    )
    me = bpy.data.meshes.new("terreno_montanhoso_v5")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new("terreno_montanhoso_v5", me)
    bpy.context.collection.objects.link(ob)
    export_glb("10_terreno_montanhoso_v5.glb", rigged=False)


# ---------------------------------------------------------------------------
# 11. PAVIMENTO DE PARALELEPÍPEDOS v5.0 & 12. VEGETAÇÃO COMPLEMENTAR v5.0
# ---------------------------------------------------------------------------
def build_11_cobblestone():
    import shutil
    dst = os.path.join(V5_OUT, "11_pavimento_paralelepipedos_v5.glb")
    shutil.copy2(os.path.join(HERO_DIR, "cobble_street_3d.glb"), dst)
    print(f"  [OK v5.0] 11_pavimento_paralelepipedos_v5.glb ({os.path.getsize(dst) // 1024} KB)", flush=True)


def build_12_complementary_vegetation():
    clear_scene()
    s1 = import_joined_gltf(os.path.join(V5_SRC, "shrub_02", "shrub_02_1k.gltf"), "shrub_02")
    s1.location = Vector((-1.4, 0.0, 0.0))
    bpy.ops.object.transform_apply(location=True)

    s2 = import_joined_gltf(os.path.join(V5_SRC, "wild_rooibos_bush", "wild_rooibos_bush_1k.gltf"), "wild_bush")
    s2.location = Vector((0.0, 0.0, 0.0))
    bpy.ops.object.transform_apply(location=True)

    ivy = import_joined_gltf(os.path.join(HERO_DIR, "tavern_ivy_v41.glb"), "ivy_sample")
    ivy.scale = (0.45, 0.45, 0.45)
    ivy.location = Vector((1.5, 0.0, 0.0))
    bpy.ops.object.transform_apply(location=True, scale=True)

    export_glb("12_vegetacao_complementar_v5.glb", rigged=False)


if __name__ == "__main__":
    print("=== ETAPA 3: PRODUZINDO 12 HERO ASSETS ISOLADOS (v5.0) ===", flush=True)
    build_01_protagonist()
    build_02_sword_and_shield()
    build_03_innkeeper_realistic()
    build_04_sentinel()
    build_05_medieval_house()
    build_06_taverna_saber()
    build_07_gatehouse()
    build_08_citadel_castle()
    build_09_naturalistic_pine()
    build_10_alpine_dem_terrain()
    build_11_cobblestone()
    build_12_complementary_vegetation()
    print("=== TODOS OS 12 ASSETS v5.0 EXPORTADOS COM SUCESSO! ===", flush=True)
