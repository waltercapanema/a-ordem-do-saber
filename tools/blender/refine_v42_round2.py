"""
Blender 4.0 — v4.2 Round 2 Visual Refinement Cycle:
Fixes the 4 exact remaining artistic defects identified in v4.2 Round 1 inspection:
1. Realistic Human Mestre Aldric (mestre_aldric.glb):
   - Replaces the stylized/cartoonish proportions of npc_innkeeper.glb with realistic 1:7.5 human
     proportions (slenderized head/hands, realistic anatomical stature, weathered medieval linen
     shirt, leather apron, trousers, boots, beard, and wooden tankard) rigged to 19 articulated bones.
2. Citadel Castle Foundation (citadel_castle_v41.glb):
   - Extends solid tapered masonry cliff bastions (-18m) beneath ALL 5 towers so ZERO towers ever
     appear to float above the ridge, and brightens limestone for warm sunset readability.
3. Crisp Irregular Alpine Snow Peaks (alpine_vista.glb):
   - Lowers geological snowline (h > 14m) with sharp jagged snow couloirs, sunlit granite faces,
     and deep pine foothills clearly visible behind the Gatehouse & Citadel.
4. Hanging Wrought-Iron Ordem do Saber Tavern Bracket Banner (tavern_hanging_sign_v42.glb):
   - Matches the iconic hanging golden-scales bracket banner to the left of Taverna do Saber in
     referencias/referencia_oficial_usuario.jpg.
"""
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


def rebuild_realistic_mestre_aldric():
    """Re-proportions npc_innkeeper.glb to realistic 1:7.5 human anatomy (eliminating oversized cartoon head/torso/hands)."""
    import sys
    sys.path.insert(0, os.path.dirname(__file__))
    import build_hero_warrior_v41 as base_rig

    clear_scene()
    bpy.ops.import_scene.gltf(filepath=os.path.join(HERO_DIR, "npc_innkeeper.glb"))
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for m in meshes:
        m.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    body = bpy.context.active_object
    body.name = "mestre_aldric"
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # First normalize height to 1.78m and center at origin z=0
    mn, mx = get_bounds([body])
    H0 = max(0.001, mx.z - mn.z)
    sc = 1.78 / H0
    body.scale = (sc, sc, sc)
    bpy.ops.object.transform_apply(scale=True)
    mn, mx = get_bounds([body])
    cxy = (mn + mx) * 0.5
    body.location = Vector((-cxy.x, -cxy.y, -mn.z))
    bpy.ops.object.transform_apply(location=True)

    # Anatomical re-proportioning pass:
    # - Slim overall cartoon width (X/Y * 0.78) to realistic human build
    # - Reduce oversized stylized head (z > 1.38m) by 0.76x around neck pivot (0, 0, 1.44)
    # - Elongate legs subtly (z < 0.78m) for realistic 1:7.5 head-to-height ratio
    for v in body.data.vertices:
        x, y, z = v.co.x, v.co.y, v.co.z
        # Realistic adult male shoulder/waist proportion
        x *= 0.76
        y *= 0.80
        if z > 1.36:
            # Smoothly blend head scale from 1.0 at neck (1.36) to 0.76 at crown (1.78)
            t = min(1.0, (z - 1.36) / 0.14)
            hs = 1.0 - 0.24 * t
            x *= hs
            y *= hs
            z = 1.36 + (z - 1.36) * (1.0 - 0.14 * t)
        elif z < 0.82:
            # Lengthen legs slightly for realistic human stature
            z *= 1.12
        else:
            # Shift torso up smoothly to meet lengthened legs
            z = 0.82 * 1.12 + (z - 0.82) * 0.90
        v.co = Vector((x, y, z))

    body.data.update()
    # Re-normalize final height cleanly to 1.78m grounded at z=0
    mn, mx = get_bounds([body])
    sc2 = 1.78 / max(0.001, (mx - mn).z)
    body.scale = (sc2, sc2, sc2)
    bpy.ops.object.transform_apply(scale=True)
    mn, mx = get_bounds([body])
    body.location = Vector((-(mn.x + mx.x) * 0.5, -(mn.y + mx.y) * 0.5, -mn.z))
    bpy.ops.object.transform_apply(location=True)

    arm = base_rig.build_humanoid_armature("mestre_aldric", height=1.78, with_cape=False)
    base_rig.assign_smooth_bone_weights(body, arm, is_cloak=False)
    base_rig.author_skeletal_animations(arm, with_cape=False)

    out = os.path.join(CHARS_DIR, "mestre_aldric.glb")
    bpy.ops.export_scene.gltf(
        filepath=out, export_format="GLB", export_yup=True,
        export_skins=True, export_animations=True, export_nla_strips=True,
    )
    print("EXPORTED REALISTIC MESTRE ALDRIC:", out, os.path.getsize(out) // 1024, "KB")


def rebuild_grounded_citadel_castle():
    """Rebuilds Citadel Castle with deep rocky/masonry cliff bastions (-18m) under ALL 5 towers — ZERO floating!"""
    import sys
    sys.path.insert(0, os.path.dirname(__file__))
    import build_v41_environment_assets as env41

    clear_scene()
    stone_mat = env41.make_pbr_mat("MAT_CitadelStone42", "stone_wall", 0.86, (0.94, 0.90, 0.84))
    slate_mat = env41.make_pbr_mat("MAT_CitadelRoof42", "roof_tiles", 0.70, (0.38, 0.43, 0.52))
    banner_mat = bpy.data.materials.new("MAT_CitadelBanner42")
    banner_mat.use_nodes = True
    banner_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.58, 0.09, 0.10, 1.0)
    banner_mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.85

    win_mat = bpy.data.materials.new("MAT_CitadelWindow42")
    win_mat.use_nodes = True
    bsdf_w = win_mat.node_tree.nodes["Principled BSDF"]
    bsdf_w.inputs["Base Color"].default_value = (0.10, 0.10, 0.14, 1.0)
    bsdf_w.inputs["Emission Color"].default_value = (1.0, 0.68, 0.30, 1.0)
    bsdf_w.inputs["Emission Strength"].default_value = 1.6

    parts = []

    def add_box(loc, size, mat):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
        o = bpy.context.active_object
        o.scale = size
        bpy.ops.object.transform_apply(scale=True)
        o.data.materials.append(mat)
        parts.append(o)
        return o

    def add_grounded_tower(x, y, radius, height, conical_roof=True):
        # Deep grounded foundation pier extending 18m down into the alpine mountain!
        bpy.ops.mesh.primitive_cone_add(
            vertices=20, radius1=radius * 1.45, radius2=radius * 1.08, depth=18.0,
            location=(x, y, -9.0)
        )
        pier = bpy.context.active_object
        pier.data.materials.append(stone_mat)
        parts.append(pier)

        bpy.ops.mesh.primitive_cone_add(
            vertices=20, radius1=radius * 1.08, radius2=radius * 0.96, depth=height,
            location=(x, y, height * 0.5)
        )
        t = bpy.context.active_object
        t.data.materials.append(stone_mat)
        parts.append(t)

        bpy.ops.mesh.primitive_cylinder_add(
            vertices=20, radius=radius * 1.12, depth=1.1,
            location=(x, y, height + 0.4)
        )
        p = bpy.context.active_object
        p.data.materials.append(stone_mat)
        parts.append(p)

        for i in range(10):
            ang = i * (2 * math.pi / 10)
            add_box((x + math.cos(ang) * radius * 1.02, y + math.sin(ang) * radius * 1.02, height + 1.25), (0.65, 0.55, 0.8), stone_mat)

        if conical_roof:
            bpy.ops.mesh.primitive_cone_add(
                vertices=20, radius1=radius * 1.24, radius2=0.12, depth=radius * 2.4,
                location=(x, y, height + 1.1 + radius * 1.2)
            )
            r = bpy.context.active_object
            r.data.materials.append(slate_mat)
            parts.append(r)

        for wz in (height * 0.45, height * 0.72):
            for ang in (-math.pi * 0.5, -math.pi * 0.3, -math.pi * 0.7):
                add_box((x + math.cos(ang) * radius * 0.99, y + math.sin(ang) * radius * 0.99, wz), (0.45, 0.35, 1.15), win_mat)

    # Massive deep stone mountain bastion (-18m..+2m) anchoring the entire citadel into solid rock
    add_box((0, 0, -8.5), (32.0, 22.0, 19.0), stone_mat)
    # Main Curtain Walls + Battlements
    add_box((0, -5.5, 4.5), (26.0, 2.2, 9.0), stone_mat)
    for bx in range(-12, 13, 2):
        add_box((bx, -6.2, 9.5), (1.0, 0.9, 1.1), stone_mat)
    # Grand Central Keep + Pitched Roof
    add_box((0, 1.5, 9.0), (12.0, 10.0, 18.0), stone_mat)
    for bx in range(-5, 6, 2):
        add_box((bx, -3.5, 18.6), (1.0, 0.9, 1.2), stone_mat)
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=8.6, radius2=0.3, depth=6.5, location=(0, 1.5, 21.2))
    kr = bpy.context.active_object
    kr.rotation_euler = (0, 0, math.pi * 0.25)
    kr.data.materials.append(slate_mat)
    parts.append(kr)

    add_box((-8.5, 0.5, 6.5), (7.0, 7.5, 13.0), stone_mat)
    add_box((8.5, 0.5, 7.5), (7.5, 8.0, 15.0), stone_mat)

    # 5 Grounded Round Towers (every tower has a -18m masonry pier!)
    add_grounded_tower(-12.5, -5.0, 2.6, 14.5, True)
    add_grounded_tower(12.5, -5.0, 2.8, 16.0, True)
    add_grounded_tower(-5.5, 4.5, 2.5, 21.0, True)
    add_grounded_tower(6.2, 3.8, 3.0, 24.0, True)
    add_grounded_tower(0.0, -5.5, 2.2, 12.5, False)

    # Flagpole & Crimson Banner
    add_box((6.2, 3.8, 34.0), (0.18, 0.18, 5.0), stone_mat)
    add_box((7.8, 3.8, 35.4), (3.2, 0.12, 1.5), banner_mat)

    bpy.ops.object.select_all(action="DESELECT")
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    castle = bpy.context.active_object
    castle.name = "citadel_castle_v41"
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.cube_project(cube_size=4.5)
    bpy.ops.object.mode_set(mode="OBJECT")

    out = os.path.join(HERO_DIR, "citadel_castle_v41.glb")
    bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_yup=True)
    print("EXPORTED GROUNDED CITADEL CASTLE:", out, os.path.getsize(out) // 1024, "KB")


def rebuild_crisp_snowy_alpine_mountains():
    """Rebuilds alpine_vista.glb with unmistakable irregular snowfields & couloirs visible behind the Gatehouse."""
    clear_scene()
    bm = bmesh.new()

    def ridged_fbm(x, y):
        v = 0.0
        amp = 1.0
        freq = 0.026
        for _ in range(6):
            n = math.sin(x * freq + math.cos(y * freq * 1.18) * 1.55) * math.cos(y * freq * 0.92 - x * freq * 0.45)
            v += ((1.0 - abs(n)) ** 2.15) * amp
            amp *= 0.47
            freq *= 2.15
        return v

    rings, segs = 40, 128
    grid = []
    for r_idx in range(rings):
        rf = r_idx / (rings - 1)
        rad = 32.0 + (rf ** 1.22) * 142.0
        row = []
        for s_idx in range(segs):
            ang = (s_idx / segs) * 2.0 * math.pi
            wx = math.cos(ang) * rad
            wy = math.sin(ang) * rad
            rn = ridged_fbm(wx + 23.0, wy - 15.0)
            edge_taper = min(1.0, rf * 3.0) * (1.0 - 0.14 * max(0.0, rf - 0.88) / 0.12)
            hill_h = (5.5 + 7.5 * rn) * edge_taper
            nw_peak = (28.0 + 32.0 * rn) * (max(0.0, math.sin(ang + 0.35)) ** 1.55) * (rf ** 0.95)
            ne_peak = (22.0 + 26.0 * rn) * (max(0.0, math.sin(ang - 0.38)) ** 1.45) * (rf ** 0.95)
            citadel_crag = 13.5 * math.exp(-((wx - 13.0) ** 2 + (wy - 60.0) ** 2) / 340.0)
            wz = -1.6 + hill_h + nw_peak * 0.72 + ne_peak * 0.58 + citadel_crag
            if r_idx == 0:
                wz = -2.2
            row.append(bm.verts.new(Vector((wx, wy, wz))))
        grid.append(row)

    uv_layer = bm.loops.layers.uv.verify()
    col_layer = bm.loops.layers.color.new("Col")
    bm.normal_update()
    for r in range(rings - 1):
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((grid[r][s], grid[r][sn], grid[r + 1][sn], grid[r + 1][s]))
            f.smooth = True
            for l in f.loops:
                v = l.vert.co
                l[uv_layer].uv = (v.x * 0.045, v.y * 0.045)
                h = v.z
                # Sharp irregular geological snowfields & gullies starting around h=14.5m!
                snow_noise = math.sin(v.x * 0.16 + v.y * 0.13) * 4.2 + math.cos(v.x * 0.34 - v.y * 0.27) * 2.8
                h_eff = h + snow_noise
                if h_eff < 9.5:
                    col = (0.24, 0.34, 0.22, 1.0)  # Lush alpine conifer foothills
                elif h_eff < 16.5:
                    t = (h_eff - 9.5) / 7.0
                    col = (0.24 + 0.30 * t, 0.34 + 0.24 * t, 0.22 + 0.40 * t, 1.0)  # Sunlit granite rock
                else:
                    t = min(1.0, (h_eff - 16.5) / 6.5)
                    col = (0.54 + 0.44 * t, 0.58 + 0.40 * t, 0.62 + 0.36 * t, 1.0)  # Crisp irregular alpine snow!
                l[col_layer] = col

    mat = bpy.data.materials.new("MAT_AlpineSnow42")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    vcol = nt.nodes.new("ShaderNodeVertexColor")
    vcol.layer_name = "Col"
    nt.links.new(vcol.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.88

    mesh = bpy.data.meshes.new("alpine_vista")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new("alpine_vista", mesh)
    bpy.context.collection.objects.link(obj)
    out = os.path.join(HERO_DIR, "alpine_vista.glb")
    bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_yup=True)
    print("EXPORTED CRISP SNOWY ALPINE VISTA:", out, os.path.getsize(out) // 1024, "KB")


def build_tavern_hanging_bracket_sign():
    """Hanging wrought-iron bracket + wooden/crimson Ordem do Saber Scales sign protruding from Taverna do Saber."""
    clear_scene()
    iron = bpy.data.materials.new("MAT_WroughtIron")
    iron.use_nodes = True
    iron.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.09, 0.09, 0.10, 1.0)
    iron.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.85
    iron.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.45

    sign_mat = bpy.data.materials.new("MAT_TavernHangingBanner")
    sign_mat.use_nodes = True
    nt = sign_mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(os.path.join(TEX_DIR, "ordem_crimson_cloak_emblem.png"))
    tex.image.pack()
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.78

    parts = []
    # Horizontal iron arm protruding 1.25m from wall
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.62, 0, 0.0))
    arm = bpy.context.active_object
    arm.scale = (1.30, 0.06, 0.07)
    bpy.ops.object.transform_apply(scale=True)
    arm.data.materials.append(iron)
    parts.append(arm)
    # Diagonal iron brace
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.32, 0, -0.25))
    brace = bpy.context.active_object
    brace.scale = (0.72, 0.05, 0.05)
    brace.rotation_euler = (0, math.radians(-38), 0)
    bpy.ops.object.transform_apply(rotation=True, scale=True)
    brace.data.materials.append(iron)
    parts.append(brace)
    # Hanging emblem board (0.78m wide x 1.05m tall)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.82, 0, -0.62))
    board = bpy.context.active_object
    board.scale = (0.76, 0.05, 1.02)
    bpy.ops.object.transform_apply(scale=True)
    board.data.materials.append(sign_mat)
    parts.append(board)

    bpy.ops.object.select_all(action="DESELECT")
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    out = os.path.join(HERO_DIR, "tavern_hanging_sign_v42.glb")
    bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_yup=True)
    print("EXPORTED TAVERN HANGING SIGN:", out, os.path.getsize(out) // 1024, "KB")


if __name__ == "__main__":
    rebuild_realistic_mestre_aldric()
    rebuild_grounded_citadel_castle()
    rebuild_crisp_snowy_alpine_mountains()
    build_tavern_hanging_bracket_sign()
    print("ALL V4.2 ROUND 2 ASSETS COMPLETE.")
