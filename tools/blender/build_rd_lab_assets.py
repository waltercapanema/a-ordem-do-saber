"""
A Ordem do Saber — Visual R&D Lab (Blender 4.0.2 Production & Cycles Lightmap Baker)
1. Constrói uma edificação medieval original (Casa da Ordem / Estalagem de Pedra e Enxaimel)
   com texturas PBR 2K CC0 Poly Haven + porta arqueada fotogramétrica (large_castle_door) + lanterna (wooden_lantern_01).
2. Gera UV2 dedicado sem sobreposição (Smart UV Project) e faz BAKE REAL DE LIGHTMAP NO CYCLES
   (iluminação direta + indireta golden hour + AO), salvando assets/rd_lab/rd_building_lightmap.png.
3. Constrói terreno de elevação 30m x 30m + afloramentos rochosos Poly Haven (rock_face_01).
4. Renderiza referências de controle no Blender Cycles para validação em 3 ambientes
   (Blender Cycles vs Independent glTF Viewer vs Three.js LAB A / LAB B).
"""
import math
import os
import bpy
import bmesh
from mathutils import Vector, Euler

ROOT = "/home/antigravity/ordem-do-saber"
TEX_DIR = os.path.join(ROOT, "assets", "textures")
V5_SRC = os.path.join(ROOT, "assets", "v5_source")
CHARS_DIR = os.path.join(ROOT, "assets", "characters")
RD_OUT = os.path.join(ROOT, "assets", "rd_lab")
VAL_OUT = os.path.join(ROOT, "docs", "rd_lab", "validation")
os.makedirs(RD_OUT, exist_ok=True)
os.makedirs(VAL_OUT, exist_ok=True)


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


def make_pbr_tex_mat(name, base_col, rough=0.82, metal=0.0, diff_file=None, nor_file=None, rough_file=None):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = base_col
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal

    if diff_file and os.path.exists(diff_file):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(diff_file)
        t.image.pack()
        nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    if rough_file and os.path.exists(rough_file):
        tr = nt.nodes.new("ShaderNodeTexImage")
        tr.image = bpy.data.images.load(rough_file)
        tr.image.colorspace_settings.name = "Non-Color"
        tr.image.pack()
        nt.links.new(tr.outputs["Color"], bsdf.inputs["Roughness"])
    if nor_file and os.path.exists(nor_file):
        tn = nt.nodes.new("ShaderNodeTexImage")
        tn.image = bpy.data.images.load(nor_file)
        tn.image.colorspace_settings.name = "Non-Color"
        tn.image.pack()
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = 1.15
        nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def find_tex(prefix, kind):
    for ext in ("jpg", "png"):
        p = os.path.join(TEX_DIR, f"{prefix}_{kind}.{ext}")
        if os.path.exists(p):
            return p
    return None


def import_isolated(path, name):
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH" and o not in before]
    bpy.ops.object.select_all(action="DESELECT")
    for m in meshes:
        m.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    ob = bpy.context.active_object
    ob.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return ob


def build_medieval_building_with_cycles_lightmap():
    """
    Original 2-story medieval half-timbered stone hall (7.4m x 6.2m x 7.8m) with:
    - Real 2K Poly Haven PBR stone masonry, weathered oak timber, lime plaster, clay roof tiles
    - Recessed Poly Haven photogrammetry arched castle door (large_castle_door)
    - Timber-framed upper jetty overhang, stone chimney, mullioned glowing windows, stone foundation plinth
    - Dedicated UV2 (UVMap_Light) + REAL Blender Cycles GI Lightmap Bake (1024x1024)!
    """
    clear_scene()
    mat_stone = make_pbr_tex_mat(
        "MAT_RD_Stone", (0.55, 0.51, 0.45, 1.0), 0.90, 0.0,
        find_tex("stone_wall", "diff"), find_tex("stone_wall", "nor"), find_tex("stone_wall", "rough"),
    )
    mat_wood = make_pbr_tex_mat(
        "MAT_RD_OakTimber", (0.24, 0.16, 0.10, 1.0), 0.84, 0.0,
        find_tex("wood_planks", "diff"), find_tex("wood_planks", "nor"), find_tex("wood_planks", "rough"),
    )
    mat_plaster = make_pbr_tex_mat("MAT_RD_LimePlaster", (0.74, 0.68, 0.58, 1.0), 0.92, 0.0)
    mat_roof = make_pbr_tex_mat(
        "MAT_RD_ClayRoof", (0.38, 0.21, 0.14, 1.0), 0.86, 0.0,
        find_tex("roof_tiles", "diff"), find_tex("roof_tiles", "nor"), find_tex("roof_tiles", "rough"),
    )
    mat_glass = make_pbr_tex_mat("MAT_RD_WarmWindow", (0.95, 0.66, 0.28, 1.0), 0.22, 0.1)
    mat_glass.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (1.0, 0.62, 0.22, 1.0)
    mat_glass.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 2.4

    parts = []

    def add_box(name, loc, scale, mat, rot=(0, 0, 0)):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
        o = bpy.context.active_object
        o.name = name
        o.scale = scale
        o.rotation_euler = rot
        bpy.ops.object.transform_apply(rotation=True, scale=True)
        o.data.materials.append(mat)
        parts.append(o)
        return o

    # 1. Stepped stone foundation plinth & ground floor masonry (7.0 x 5.8 x 3.1m)
    add_box("Plinth", (0, 0, 0.25), (7.35, 6.15, 0.50), mat_stone)
    add_box("GroundWalls", (0, 0, 1.80), (6.95, 5.75, 2.70), mat_stone)

    # 2. Jetty-overhanging timber-framed upper story (7.45 x 6.25 x 2.55m)
    add_box("UpperPlaster", (0, 0, 4.35), (7.30, 6.10, 2.45), mat_plaster)
    # Horizontal & vertical dark oak beams (authentic medieval fachwerk!)
    for z_b in (3.14, 4.35, 5.56):
        add_box(f"BeamH_F_{z_b}", (0, -3.10, z_b), (7.52, 0.22, 0.22), mat_wood)
        add_box(f"BeamH_B_{z_b}", (0, 3.10, z_b), (7.52, 0.22, 0.22), mat_wood)
        add_box(f"BeamH_L_{z_b}", (-3.70, 0, z_b), (0.22, 6.32, 0.22), mat_wood)
        add_box(f"BeamH_R_{z_b}", (3.70, 0, z_b), (0.22, 6.32, 0.22), mat_wood)
    for x_b in (-3.65, -1.85, 0.0, 1.85, 3.65):
        add_box(f"PostF_{x_b}", (x_b, -3.10, 4.35), (0.22, 0.22, 2.55), mat_wood)
        add_box(f"PostB_{x_b}", (x_b, 3.10, 4.35), (0.22, 0.22, 2.55), mat_wood)
    for y_b in (-3.05, -1.0, 1.0, 3.05):
        add_box(f"PostL_{y_b}", (-3.70, y_b, 4.35), (0.22, 0.22, 2.55), mat_wood)
        add_box(f"PostR_{y_b}", (3.70, y_b, 4.35), (0.22, 0.22, 2.55), mat_wood)
    # Diagonal oak corbels supporting the jetty overhang
    for x_c in (-3.2, -1.6, 1.6, 3.2):
        add_box(f"Corbel_{x_c}", (x_c, -2.98, 2.86), (0.18, 0.45, 0.45), mat_wood, rot=(math.radians(32), 0, 0))

    # 3. Steep Pitched Medieval Roof with eaves overhang & ridge beam
    bm_r = bmesh.new()
    # Triangular gable ends + pitched roof slopes (eaves at z=5.45, ridge at z=8.15)
    for side in (-1, 1):
        # Roof slab slope
        add_box(
            f"RoofSlope_{side}",
            (0, side * 1.95, 6.82),
            (8.15, 4.65, 0.26),
            mat_roof,
            rot=(side * math.radians(-38), 0, 0),
        )
    add_box("RidgeBeam", (0, 0, 8.20), (8.25, 0.30, 0.32), mat_wood)
    # Gable infill triangles on left & right (-X, +X)
    for sx in (-3.62, 3.62):
        me = bpy.data.meshes.new(f"Gable_{sx}")
        bm = bmesh.new()
        v1 = bm.verts.new((sx, -3.05, 5.56))
        v2 = bm.verts.new((sx, 3.05, 5.56))
        v3 = bm.verts.new((sx, 0.0, 8.10))
        bm.faces.new((v1, v2, v3) if sx > 0 else (v2, v1, v3))
        bm.normal_update()
        bm.to_mesh(me)
        bm.free()
        me.materials.append(mat_plaster)
        ob = bpy.data.objects.new(f"Gable_{sx}", me)
        bpy.context.collection.objects.link(ob)
        parts.append(ob)

    # 4. Stone Chimney on right slope
    add_box("ChimneyBase", (2.4, 1.4, 6.9), (1.15, 1.15, 3.8), mat_stone)
    add_box("ChimneyCap", (2.4, 1.4, 8.85), (1.35, 1.35, 0.22), mat_stone)

    # 5. Recessed Mullioned Windows with warm interior amber glow
    for wx, wy, wz in [(-2.2, -2.90, 1.85), (2.2, -2.90, 1.85), (-2.6, -3.08, 4.35), (0.0, -3.08, 4.35), (2.6, -3.08, 4.35)]:
        add_box(f"WinFrame_{wx}_{wz}", (wx, wy - 0.05, wz), (1.12, 0.18, 1.24), mat_wood)
        add_box(f"WinGlass_{wx}_{wz}", (wx, wy - 0.08, wz), (0.86, 0.08, 0.98), mat_glass)

    # 6. Join static building geometry for clean UV1 (tileable PBR) + UV2 (Cycles Lightmap!)
    bpy.ops.object.select_all(action="DESELECT")
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    bldg = bpy.context.active_object
    bldg.name = "RD_MedievalBuilding"

    # Box-project UV1 for crisp consistent texel density
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.cube_project(cube_size=2.5)
    bpy.ops.object.mode_set(mode="OBJECT")

    # Create non-overlapping UV2 ("UVMap_Light") for Blender Cycles Global Illumination Bake!
    uv2 = bldg.data.uv_layers.new(name="UVMap_Light")
    bldg.data.uv_layers.active = uv2
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")

    # 7. BAKE REAL BLENDER CYCLES GLOBAL ILLUMINATION LIGHTMAP (Direct + Indirect Golden Hour Bounce!)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 24
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 3

    world = bpy.data.worlds.new("BakeWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.34, 0.42, 0.58, 1.0)  # Cool sky indirect bounce
    bg.inputs[1].default_value = 0.75

    sun_d = bpy.data.lights.new("BakeSun", type="SUN")
    sun_d.energy = 3.8
    sun_d.color = (1.0, 0.84, 0.62)  # Warm golden-hour sun
    sun_o = bpy.data.objects.new("BakeSun", sun_d)
    sun_o.rotation_euler = (math.radians(62), 0, math.radians(-38))
    scene.collection.objects.link(sun_o)

    # Add ground plane bounce reflector for realistic warm cobblestone bounce under eaves
    bpy.ops.mesh.primitive_plane_add(size=24.0, location=(0, 0, 0.0))
    gnd = bpy.context.active_object
    gnd.data.materials.append(make_pbr_tex_mat("MAT_BounceGround", (0.32, 0.25, 0.19, 1.0), 0.92))

    lm_img = bpy.data.images.new("rd_building_lightmap", width=1024, height=1024, alpha=False)
    for m in bldg.data.materials:
        nt = m.node_tree
        node = nt.nodes.new("ShaderNodeTexImage")
        node.image = lm_img
        nt.nodes.active = node

    bpy.ops.object.select_all(action="DESELECT")
    bldg.select_set(True)
    bpy.context.view_layer.objects.active = bldg
    scene.render.bake.use_pass_direct = True
    scene.render.bake.use_pass_indirect = True
    scene.render.bake.use_pass_color = False  # Pure lighting irradiance (Afterlight method — NO double albedo!)
    scene.render.bake.margin = 4
    bpy.ops.object.bake(type="DIFFUSE")

    lm_path = os.path.join(RD_OUT, "rd_building_lightmap.png")
    lm_img.filepath_raw = lm_path
    lm_img.file_format = "PNG"
    lm_img.save()
    print(f"  [CYCLES BAKE OK] {lm_path} ({os.path.getsize(lm_path) // 1024} KB)", flush=True)

    # Remove bake ground & temporary bake nodes, set UV1 back as primary UV
    bpy.data.objects.remove(gnd, do_unlink=True)
    for m in bldg.data.materials:
        nt = m.node_tree
        for n in list(nt.nodes):
            if n.type == "TEX_IMAGE" and n.image == lm_img:
                nt.nodes.remove(n)
    bldg.data.uv_layers.active_index = 0

    # 8. Attach Poly Haven photogrammetry arched castle door & wooden lantern (dynamic/detail props)
    door = import_isolated(os.path.join(V5_SRC, "large_castle_door", "large_castle_door_1k.gltf"), "RD_CastleDoor_PH")
    mn_d, mx_d = get_bounds([door])
    sc_d = 2.45 / max(0.01, (mx_d - mn_d).z)
    door.scale = (sc_d, sc_d, sc_d)
    bpy.ops.object.transform_apply(scale=True)
    mn_d, mx_d = get_bounds([door])
    door.location = Vector((-(mn_d.x + mx_d.x) * 0.5, -2.92 - mx_d.y, 0.35 - mn_d.z))
    bpy.ops.object.transform_apply(location=True)

    lant = import_isolated(os.path.join(V5_SRC, "wooden_lantern_01", "wooden_lantern_01_1k.gltf"), "RD_Lantern_PH")
    mn_l, mx_l = get_bounds([lant])
    sc_l = 0.48 / max(0.01, (mx_l - mn_l).z)
    lant.scale = (sc_l, sc_l, sc_l)
    bpy.ops.object.transform_apply(scale=True)
    lant.location = Vector((1.28, -3.12, 2.45))
    bpy.ops.object.transform_apply(location=True)

    out = os.path.join(RD_OUT, "rd_medieval_building.glb")
    bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_yup=True)
    print(f"  [EXPORT OK] {out} ({os.path.getsize(out) // 1024} KB)", flush=True)


def build_terrain_30m():
    """30m x 30m elevation terrain (64x64) with slight sunken cobblestone court & gentle rolling mossy perimeter."""
    clear_scene()
    N = 65
    size = 44.0  # 30x30m core + gentle 7m border skirt
    bm = bmesh.new()
    grid = []
    for iy in range(N):
        y = (iy / (N - 1) - 0.5) * size
        row = []
        for ix in range(N):
            x = (ix / (N - 1) - 0.5) * size
            r = math.hypot(x, y)
            # Flat cobblestone courtyard inside r < 9m, natural rolling hills outside
            rim = max(0.0, (r - 8.5) / 14.0) ** 1.4
            h = (
                rim * (1.8 + 0.9 * math.sin(x * 0.22 + 0.4) * math.cos(y * 0.19 - 0.3))
                + 0.12 * math.sin(x * 0.55) * math.cos(y * 0.48) * min(1.0, rim * 2.0)
            )
            # Slight depression for the small reflective puddle at (x=2.2, y=-3.2 in Blender -> z=+3.2 in Three)
            dp = math.hypot((x - 2.2) / 1.9, (y + 3.2) / 2.6)
            if dp < 1.0:
                h -= 0.08 * (1.0 - dp * dp)
            row.append(bm.verts.new(Vector((x, y, h))))
        grid.append(row)

    uv_layer = bm.loops.layers.uv.verify()
    for iy in range(N - 1):
        for ix in range(N - 1):
            f = bm.faces.new((grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix]))
            f.smooth = True
            for l in f.loops:
                l[uv_layer].uv = (l.vert.co.x * 0.25, l.vert.co.y * 0.25)
    bm.normal_update()

    mat = make_pbr_tex_mat(
        "MAT_RD_Ground", (0.48, 0.44, 0.36, 1.0), 0.92, 0.0,
        find_tex("cobblestone", "diff"), find_tex("cobblestone", "nor"), find_tex("cobblestone", "rough"),
    )
    me = bpy.data.meshes.new("RD_Terrain30m")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new("RD_Terrain30m", me)
    bpy.context.collection.objects.link(ob)

    out = os.path.join(RD_OUT, "rd_terrain_30m.glb")
    bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_yup=True)
    print(f"  [EXPORT OK] {out} ({os.path.getsize(out) // 1024} KB)", flush=True)


def render_cycles_validation_refs():
    """Renders 4 key validation models in Blender Cycles (same camera/HDRI baseline) for 3-environment comparison."""
    targets = [
        (os.path.join(RD_OUT, "qc_damaged_helmet.glb"), "qc_damaged_helmet"),
        (os.path.join(RD_OUT, "rd_medieval_building.glb"), "rd_medieval_building"),
        (os.path.join(CHARS_DIR, "guerreiro_ordem.glb"), "guerreiro_ordem"),
        (os.path.join(V5_SRC, "antique_estoc", "antique_estoc_1k.gltf"), "antique_estoc"),
    ]
    for path, tag in targets:
        clear_scene()
        scene = bpy.context.scene
        scene.render.engine = "CYCLES"
        scene.cycles.device = "CPU"
        scene.cycles.samples = 24
        scene.cycles.use_denoising = False
        scene.render.resolution_x = 640
        scene.render.resolution_y = 480
        scene.view_settings.view_transform = "AgX"

        world = bpy.data.worlds.new("ValWorld")
        scene.world = world
        world.use_nodes = True
        nt = world.node_tree
        bg = nt.nodes["Background"]
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(os.path.join(TEX_DIR, "belfast_sunset_puresky_1k.hdr"))
        nt.links.new(env.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 0.85

        bpy.ops.import_scene.gltf(filepath=path)
        meshes = [o for o in scene.objects if o.type == "MESH"]
        mn, mx = get_bounds(meshes)
        center = (mn + mx) * 0.5
        rad = max(0.3, (mx - mn).length * 0.5)

        sun_d = bpy.data.lights.new("Sun", type="SUN")
        sun_d.energy = 3.0
        sun_d.color = (1.0, 0.88, 0.72)
        sun_o = bpy.data.objects.new("Sun", sun_d)
        sun_o.rotation_euler = (math.radians(52), 0, math.radians(-35))
        scene.collection.objects.link(sun_o)

        cam_d = bpy.data.cameras.new("Cam")
        cam_d.lens = 50
        cam = bpy.data.objects.new("Cam", cam_d)
        scene.collection.objects.link(cam)
        scene.camera = cam

        dist = rad * 2.55
        pos = center + Vector((dist * 0.48, -dist * 0.88, dist * 0.28))
        cam.location = pos
        cam.rotation_euler = (center - pos).normalized().to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(VAL_OUT, f"blender_{tag}.png")
        bpy.ops.render.render(write_still=True)
        print(f"  [CYCLES VAL OK] blender_{tag}.png", flush=True)


if __name__ == "__main__":
    print("=== VISUAL R&D LAB: BLENDER PRODUCTION + CYCLES LIGHTMAP BAKE ===", flush=True)
    build_medieval_building_with_cycles_lightmap()
    build_terrain_30m()
    render_cycles_validation_refs()
    print("=== R&D LAB BLENDER ASSETS & CYCLES REFS COMPLETE ===", flush=True)
