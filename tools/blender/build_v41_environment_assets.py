"""
Blender 4.0 — Environment & Landscape Reconstruction v4.1:
1. Decimate Poly Haven CC0 fir_sapling_medium into lean hero_pine_ph.glb (~2.5 MB)
2. Sculpt a rich, detailed multi-tower Medieval Hilltop Citadel (citadel_castle_v41.glb) with conical
   roofs, corbeled battlements, gothic windows, curtain walls, and crimson banners — replacing boxy hilltop_castle.glb
3. Build multi-octave ridged-multifractal Snowy Alpine Mountains + 360° wooded valley rim (alpine_vista.glb)
   so ZERO empty horizon exists in any direction
4. Sculpt 3D Climbing Ivy Vines & Violet Medieval Blossoms (tavern_ivy_v41.glb) for Taverna do Saber facade
5. Sculpt weathered Medieval Stone Perimeter Walls (stone_wall_section.glb)
"""
import math
import os
import random
import bpy
import bmesh
from mathutils import Vector, Euler, Matrix

ROOT = "/home/antigravity/ordem-do-saber"
HERO_DIR = os.path.join(ROOT, "assets", "hero_v4")
TEX_DIR = os.path.join(ROOT, "assets", "textures")


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_pbr_mat(name, tex_prefix, roughness=0.85, color_tint=(1, 1, 1), metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic

    diff_p = os.path.join(TEX_DIR, f"{tex_prefix}_diff.jpg")
    nor_p = os.path.join(TEX_DIR, f"{tex_prefix}_nor.jpg")
    rough_p = os.path.join(TEX_DIR, f"{tex_prefix}_rough.jpg")

    if os.path.exists(diff_p):
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(diff_p)
        tex.image.pack()
        if color_tint != (1, 1, 1):
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.blend_type = "MULTIPLY"
            mix.inputs["Factor"].default_value = 1.0
            mix.inputs[7].default_value = (*color_tint, 1.0)
            nt.links.new(tex.outputs["Color"], mix.inputs[6])
            nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
        else:
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (*color_tint, 1.0)

    if os.path.exists(nor_p):
        t_nor = nt.nodes.new("ShaderNodeTexImage")
        t_nor.image = bpy.data.images.load(nor_p)
        t_nor.image.colorspace_settings.name = "Non-Color"
        t_nor.image.pack()
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = 1.15
        nt.links.new(t_nor.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    if os.path.exists(rough_p):
        t_r = nt.nodes.new("ShaderNodeTexImage")
        t_r.image = bpy.data.images.load(rough_p)
        t_r.image.colorspace_settings.name = "Non-Color"
        t_r.image.pack()
        nt.links.new(t_r.outputs["Color"], bsdf.inputs["Roughness"])

    return mat


def decimate_polyhaven_fir():
    """Decimates Poly Haven fir_sapling_medium (72 MB raw) to a lean ~2.5 MB hero_pine_ph.glb."""
    src = os.path.join(HERO_DIR, "ph_fir", "fir_sapling_medium_1k.gltf")
    dst = os.path.join(HERO_DIR, "hero_pine_ph.glb")
    if not os.path.exists(src):
        print("SKIP fir: source not found")
        return
    clear_scene()
    bpy.ops.import_scene.gltf(filepath=src)
    for obj in bpy.context.scene.objects:
        if obj.type == "MESH":
            bpy.context.view_layer.objects.active = obj
            dec = obj.modifiers.new("Decimate", "DECIMATE")
            dec.ratio = 0.14
            bpy.ops.object.modifier_apply(modifier="Decimate")
            # Scale up sapling to a 9m alpine pine
            obj.scale = (3.4, 3.4, 3.6)
            bpy.ops.object.transform_apply(scale=True)
    bpy.ops.export_scene.gltf(filepath=dst, export_format="GLB", export_yup=True)
    print("EXPORTED PINE:", dst, os.path.getsize(dst) // 1024, "KB")


def build_detailed_citadel_castle():
    """High-detail multi-tower medieval stone citadel with conical roofs, battlements, windows, and banners."""
    clear_scene()
    stone_mat = make_pbr_mat("MAT_CitadelStone", "stone_wall", 0.88, (0.86, 0.84, 0.80))
    slate_mat = make_pbr_mat("MAT_CitadelRoof", "roof_tiles", 0.72, (0.36, 0.40, 0.48))
    banner_mat = bpy.data.materials.new("MAT_CitadelBanner")
    banner_mat.use_nodes = True
    banner_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.52, 0.08, 0.09, 1.0)
    banner_mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.85

    win_mat = bpy.data.materials.new("MAT_CitadelWindow")
    win_mat.use_nodes = True
    bsdf_w = win_mat.node_tree.nodes["Principled BSDF"]
    bsdf_w.inputs["Base Color"].default_value = (0.08, 0.09, 0.12, 1.0)
    bsdf_w.inputs["Emission Color"].default_value = (1.0, 0.62, 0.24, 1.0)
    bsdf_w.inputs["Emission Strength"].default_value = 1.4

    parts = []

    def add_box(loc, size, mat):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
        o = bpy.context.active_object
        o.scale = size
        bpy.ops.object.transform_apply(scale=True)
        o.data.materials.append(mat)
        parts.append(o)
        return o

    def add_round_tower(x, y, z_base, radius, height, conical_roof=True):
        # Tapered stone tower shaft
        bpy.ops.mesh.primitive_cone_add(
            vertices=20, radius1=radius * 1.08, radius2=radius * 0.96, depth=height,
            location=(x, y, z_base + height * 0.5)
        )
        t = bpy.context.active_object
        t.data.materials.append(stone_mat)
        parts.append(t)
        # Corbeled parapet ring
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=20, radius=radius * 1.12, depth=1.1,
            location=(x, y, z_base + height + 0.4)
        )
        p = bpy.context.active_object
        p.data.materials.append(stone_mat)
        parts.append(p)
        # Crenelations around top
        for i in range(10):
            ang = i * (2 * math.pi / 10)
            mx = x + math.cos(ang) * radius * 1.02
            my = y + math.sin(ang) * radius * 1.02
            add_box((mx, my, z_base + height + 1.25), (0.65, 0.55, 0.8), stone_mat)
        if conical_roof:
            bpy.ops.mesh.primitive_cone_add(
                vertices=20, radius1=radius * 1.22, radius2=0.12, depth=radius * 2.4,
                location=(x, y, z_base + height + 1.1 + radius * 1.2)
            )
            r = bpy.context.active_object
            r.data.materials.append(slate_mat)
            parts.append(r)
        # Glowing arched embrasure windows
        for wz in (z_base + height * 0.45, z_base + height * 0.72):
            for ang in (-math.pi * 0.5, -math.pi * 0.3, -math.pi * 0.7):
                wx = x + math.cos(ang) * (radius * 0.99)
                wy = y + math.sin(ang) * (radius * 0.99)
                add_box((wx, wy, wz), (0.45, 0.35, 1.15), win_mat)

    # Rocky foundation plinth so citadel seats naturally into the mountain peak
    add_box((0, 0, -2.5), (30.0, 20.0, 7.0), stone_mat)
    # Main Curtain Walls + Battlements
    add_box((0, -5.5, 4.5), (26.0, 2.2, 9.0), stone_mat)
    for bx in range(-12, 13, 2):
        add_box((bx, -6.2, 9.5), (1.0, 0.9, 1.1), stone_mat)
    # Grand Central Keep
    add_box((0, 1.5, 9.0), (12.0, 10.0, 18.0), stone_mat)
    for bx in range(-5, 6, 2):
        add_box((bx, -3.5, 18.6), (1.0, 0.9, 1.2), stone_mat)
    # Pitched Keep Roof
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=8.6, radius2=0.3, depth=6.5, location=(0, 1.5, 21.2))
    kr = bpy.context.active_object
    kr.rotation_euler = (0, 0, math.pi * 0.25)
    kr.data.materials.append(slate_mat)
    parts.append(kr)

    # Secondary East & West Palace Wings
    add_box((-8.5, 0.5, 6.5), (7.0, 7.5, 13.0), stone_mat)
    add_box((8.5, 0.5, 7.5), (7.5, 8.0, 15.0), stone_mat)

    # 5 Distinct Round Medieval Towers with Conical Roofs & Turrets
    add_round_tower(-12.5, -5.0, 0.0, 2.6, 14.5, True)
    add_round_tower(12.5, -5.0, 0.0, 2.8, 16.0, True)
    add_round_tower(-5.5, 4.5, 0.0, 2.5, 21.0, True)
    add_round_tower(6.2, 3.8, 0.0, 3.0, 24.0, True)
    add_round_tower(0.0, -5.5, 0.0, 2.2, 12.5, False)

    # Flagpole & Crimson Banner atop tallest keep
    add_box((6.2, 3.8, 34.0), (0.18, 0.18, 5.0), stone_mat)
    add_box((7.8, 3.8, 35.4), (3.2, 0.12, 1.5), banner_mat)

    # Apply smart UV box projection to all stone/roof parts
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
    print("EXPORTED CITADEL CASTLE:", out, os.path.getsize(out) // 1024, "KB")


def build_alpine_mountains_and_valley():
    """Jagged ridged-multifractal snowy alpine mountains (North) + 360° wooded enclosing hills (no empty horizon!)."""
    clear_scene()
    bm = bmesh.new()

    def ridged_noise(x, y):
        v = 0.0
        amp = 1.0
        freq = 0.025
        for _ in range(5):
            n = math.sin(x * freq + math.cos(y * freq * 1.15) * 1.4) * math.cos(y * freq * 0.9 - x * freq * 0.4)
            v += (1.0 - abs(n)) ** 2 * amp
            amp *= 0.48
            freq *= 2.12
        return v

    # Create a 360° terrain ring around the village (radius 32m to 165m) with dramatic alpine peaks to the North (+Y in Blender -> -Z in glTF)
    rings = 34
    segs = 112
    grid = []
    for r_idx in range(rings):
        rf = r_idx / (rings - 1)  # 0=inner rim (30m), 1=outer skyline (165m)
        rad = 30.0 + (rf ** 1.25) * 138.0
        row = []
        for s_idx in range(segs):
            ang = (s_idx / segs) * 2.0 * math.pi
            wx = math.cos(ang) * rad
            wy = math.sin(ang) * rad  # +Y = North (-Z in Three.js)
            north_factor = max(0.0, math.sin(ang))  # 1 at pure North, 0 at South
            rn = ridged_noise(wx + 17.0, wy - 11.0)
            # Inner rim starts cleanly below ground (-1.5m), rises into rolling wooded hills (East/West/South)
            # and dramatic jagged snowy alpine peaks to the North!
            edge_taper = min(1.0, rf * 3.2) * (1.0 - 0.18 * max(0.0, rf - 0.85) / 0.15)
            hill_h = (6.5 + 8.5 * rn) * edge_taper
            alpine_h = (22.0 + 26.0 * rn) * (north_factor ** 1.35) * (rf ** 0.95)
            # Sculpt a dedicated rocky crag at x=12, y=72 (North-East) for the Citadel Castle!
            crag = 13.0 * math.exp(-((wx - 12.0) ** 2 + (wy - 72.0) ** 2) / 360.0)
            wz = -1.8 + hill_h + alpine_h + crag
            if r_idx == 0:
                wz = -2.2
            row.append(bm.verts.new(Vector((wx, wy, wz))))
        grid.append(row)

    uv_layer = bm.loops.layers.uv.verify()
    col_layer = bm.loops.layers.color.new("Col")
    for r in range(rings - 1):
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((grid[r][s], grid[r][sn], grid[r + 1][sn], grid[r + 1][s]))
            f.smooth = True
            for l in f.loops:
                v = l.vert.co
                l[uv_layer].uv = (v.x * 0.04, v.y * 0.04)
                h = v.z
                # Rich alpine palette: deep pine-green foothills -> cool charcoal granite -> crisp sunlit snow ridges
                if h < 11.0:
                    col = (0.14, 0.21, 0.12, 1.0)
                elif h < 24.0:
                    t = (h - 11.0) / 13.0
                    col = (0.14 + 0.18 * t, 0.21 + 0.11 * t, 0.12 + 0.24 * t, 1.0)
                else:
                    t = min(1.0, (h - 24.0) / 11.0)
                    col = (0.32 + 0.62 * t, 0.32 + 0.62 * t, 0.36 + 0.60 * t, 1.0)
                l[col_layer] = col

    mat = bpy.data.materials.new("MAT_AlpineVista360")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    vcol = nt.nodes.new("ShaderNodeVertexColor")
    vcol.layer_name = "Col"
    nt.links.new(vcol.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.93

    mesh = bpy.data.meshes.new("alpine_vista")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new("alpine_vista", mesh)
    bpy.context.collection.objects.link(obj)
    out = os.path.join(HERO_DIR, "alpine_vista.glb")
    bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_yup=True)
    print("EXPORTED 360 ALPINE VISTA:", out, os.path.getsize(out) // 1024, "KB")


def build_climbing_ivy_and_flowers():
    """Sculpts dense 3D climbing ivy vines with dark-green leaves and violet/pink medieval blossoms."""
    clear_scene()
    rng = random.Random(77)

    leaf_mat = bpy.data.materials.new("MAT_IvyLeaves")
    leaf_mat.use_nodes = True
    bsdf_l = leaf_mat.node_tree.nodes["Principled BSDF"]
    bsdf_l.inputs["Base Color"].default_value = (0.09, 0.24, 0.07, 1.0)
    bsdf_l.inputs["Roughness"].default_value = 0.56

    flower_mat = bpy.data.materials.new("MAT_IvyBlossoms")
    flower_mat.use_nodes = True
    bsdf_f = flower_mat.node_tree.nodes["Principled BSDF"]
    bsdf_f.inputs["Base Color"].default_value = (0.62, 0.42, 0.72, 1.0)
    bsdf_f.inputs["Roughness"].default_value = 0.62

    bm_leaves = bmesh.new()
    bm_flowers = bmesh.new()

    # 8 organic climbing tendrils spanning width 1.6m, height 5.2m
    for strand in range(8):
        x0 = (strand - 3.5) * 0.22 + rng.uniform(-0.08, 0.08)
        for step in range(42):
            t = step / 41.0
            z = t * 5.2
            x = x0 + math.sin(t * 7.5 + strand) * 0.18
            y = 0.06 + math.cos(t * 5.0 + strand) * 0.05
            # Add 3 angled diamond ivy leaves per step
            for _ in range(3):
                lx = x + rng.uniform(-0.14, 0.14)
                ly = y + rng.uniform(-0.06, 0.10)
                lz = z + rng.uniform(-0.09, 0.09)
                sz = rng.uniform(0.065, 0.125)
                rot = Euler((rng.uniform(-0.7, 0.7), rng.uniform(-0.7, 0.7), rng.uniform(0, 6.28))).to_matrix()
                pts = [
                    Vector((0, 0, 0)),
                    Vector((-sz * 0.6, sz * 0.5, 0)),
                    Vector((0, sz * 1.25, 0.015)),
                    Vector((sz * 0.6, sz * 0.5, 0)),
                ]
                vs = [bm_leaves.verts.new(Vector((lx, ly, lz)) + rot @ p) for p in pts]
                bm_leaves.faces.new(vs)
            # Scatter violet blossom clusters along mid-lower facade (matching referencia_oficial_usuario.jpg)
            if 0.08 < t < 0.72 and rng.random() < 0.28:
                fx = x + rng.uniform(-0.10, 0.10)
                fy = y + 0.08
                fz = z + rng.uniform(-0.06, 0.06)
                bmesh.ops.create_icosphere(
                    bm_flowers, subdivisions=1, radius=rng.uniform(0.032, 0.052),
                    matrix=Matrix.Translation((fx, fy, fz))
                )

    m_l = bpy.data.meshes.new("IvyLeaves")
    bm_leaves.to_mesh(m_l)
    bm_leaves.free()
    m_l.materials.append(leaf_mat)
    o_l = bpy.data.objects.new("IvyLeaves", m_l)
    bpy.context.collection.objects.link(o_l)

    m_f = bpy.data.meshes.new("IvyFlowers")
    bm_flowers.to_mesh(m_f)
    bm_flowers.free()
    m_f.materials.append(flower_mat)
    o_f = bpy.data.objects.new("IvyFlowers", m_f)
    bpy.context.collection.objects.link(o_f)

    out = os.path.join(HERO_DIR, "tavern_ivy_v41.glb")
    bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_yup=True)
    print("EXPORTED TAVERN IVY:", out, os.path.getsize(out) // 1024, "KB")


def build_stone_perimeter_wall():
    """Weathered medieval stone perimeter wall section (6m wide x 2.6m tall) to close off side horizons."""
    clear_scene()
    stone_mat = make_pbr_mat("MAT_PerimeterStone", "stone_wall", 0.90, (0.76, 0.73, 0.68))
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 1.2))
    w = bpy.context.active_object
    w.scale = (6.0, 0.75, 2.4)
    bpy.ops.object.transform_apply(scale=True)
    w.data.materials.append(stone_mat)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 2.52))
    cap = bpy.context.active_object
    cap.scale = (6.15, 0.92, 0.26)
    bpy.ops.object.transform_apply(scale=True)
    cap.data.materials.append(stone_mat)

    bpy.ops.object.select_all(action="SELECT")
    bpy.context.view_layer.objects.active = w
    bpy.ops.object.join()
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.cube_project(cube_size=2.0)
    bpy.ops.object.mode_set(mode="OBJECT")
    out = os.path.join(HERO_DIR, "stone_wall_section.glb")
    bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_yup=True)
    print("EXPORTED STONE WALL:", out, os.path.getsize(out) // 1024, "KB")


if __name__ == "__main__":
    decimate_polyhaven_fir()
    build_detailed_citadel_castle()
    build_alpine_mountains_and_valley()
    build_climbing_ivy_and_flowers()
    build_stone_perimeter_wall()
    print("ALL V4.1 ENVIRONMENT ASSETS BUILT.")
