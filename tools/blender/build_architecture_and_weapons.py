"""
Blender 4.0 headless script to generate detailed, UV-mapped medieval architecture,
fortified gate, Ordem do Saber banners, shields, and evolving swords for A Ordem do Saber.
Run with: blender --background --python tools/blender/build_architecture_and_weapons.py
"""
import bpy
import bmesh
import math
import os
from mathutils import Vector, Matrix, Euler

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT_BUILDINGS = os.path.join(ROOT, "assets", "buildings")
OUT_WEAPONS = os.path.join(ROOT, "assets", "weapons")
OUT_ENV = os.path.join(ROOT, "assets", "environments")
os.makedirs(OUT_BUILDINGS, exist_ok=True)
os.makedirs(OUT_WEAPONS, exist_ok=True)
os.makedirs(OUT_ENV, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_mat(name, color, roughness=0.7, metallic=0.0, emission=None, emission_strength=0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emission is not None:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def add_box(bm, center, size, mat_idx=0, rot_euler=None, bevel_width=0.0):
    mat = Matrix.Translation(center)
    if rot_euler is not None:
        mat = mat @ Euler(rot_euler, 'XYZ').to_matrix().to_4x4()
    mat = mat @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    verts = ret["verts"]
    faces = list({f for v in verts for f in v.link_faces})
    for f in faces:
        f.material_index = mat_idx
    if bevel_width > 0.0:
        edges = list({e for f in faces for e in f.edges})
        bmesh.ops.bevel(bm, geom=edges, offset=bevel_width, segments=2, affect='EDGES', clamp_overlap=True)
    return verts


def finalize_mesh(name, bm, materials, smooth=False):
    # Ensure UV layer 1 (box projection) + UV layer 2 (lightmap channel)
    uv1 = bm.loops.layers.uv.verify()
    uv2 = bm.loops.layers.uv.new("UVMap_Light")
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in f.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                u, v = co.x * 0.35, co.y * 0.35
            elif ax >= ay:
                u, v = co.y * 0.35, co.z * 0.35
            else:
                u, v = co.x * 0.35, co.z * 0.35
            loop[uv1].uv = (u, v)
            loop[uv2].uv = (u * 0.5 + 0.5, v * 0.5 + 0.5)
        f.smooth = smooth

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for m in materials:
        mesh.materials.append(m)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def export_glb(filepath):
    bpy.ops.export_scene.gltf(
        filepath=filepath,
        export_format='GLB',
        export_yup=True,
        export_normals=True,
        export_texcoords=True,
        export_materials='EXPORT',
    )
    print("EXPORTED:", filepath, os.path.getsize(filepath))


def add_tiled_roof(bm, width, depth, base_z, ridge_h, overhang, mat_tile, mat_wood):
    """Build pitched roof with individually modeled rows of overlapping clay/slate tiles."""
    half_w = width * 0.5 + overhang
    half_d = depth * 0.5 + overhang
    slope_len = math.hypot(half_w, ridge_h)
    slope_angle = math.atan2(ridge_h, half_w)

    # Solid roof deck under tiles
    for side in (-1, 1):
        cx = side * half_w * 0.5
        cz = base_z + ridge_h * 0.5 - 0.08
        add_box(bm, (cx, 0, cz), (slope_len + 0.15, depth + overhang * 2.0, 0.16),
                mat_idx=mat_wood, rot_euler=(0, side * slope_angle, 0))

    # Individual overlapping tile courses along both slopes
    rows = max(7, int(slope_len / 0.42))
    cols = max(8, int((depth + overhang * 2.0) / 0.48))
    tile_w = (depth + overhang * 2.0) / cols
    tile_l = slope_len / rows

    for side in (-1, 1):
        for r in range(rows):
            t = (r + 0.5) / rows
            # Slight overlap tilt per row
            x = side * half_w * (1.0 - t)
            z = base_z + ridge_h * t + 0.06
            for c in range(cols):
                y = -half_d + (c + 0.5) * tile_w
                # Deterministic subtle organic variation in height & angle
                h_jitter = ((r * 17 + c * 31) % 7 - 3) * 0.008
                a_jitter = ((r * 13 + c * 23) % 5 - 2) * 0.015
                add_box(
                    bm,
                    (x, y, z + h_jitter),
                    (tile_l * 1.12, tile_w * 0.92, 0.07),
                    mat_idx=mat_tile,
                    rot_euler=(a_jitter, side * (slope_angle - 0.06), 0),
                )

    # Ridge cap tiles along apex
    for c in range(cols):
        y = -half_d + (c + 0.5) * tile_w
        add_box(bm, (0, y, base_z + ridge_h + 0.11), (0.34, tile_w * 0.96, 0.14), mat_idx=mat_tile)

    # Gable bargeboards
    for end_y in (-half_d, half_d):
        for side in (-1, 1):
            cx = side * half_w * 0.5
            cz = base_z + ridge_h * 0.5
            add_box(bm, (cx, end_y, cz), (slope_len + 0.2, 0.14, 0.24),
                    mat_idx=mat_wood, rot_euler=(0, side * slope_angle, 0))


def add_window(bm, pos, rot_z, w, h, mat_wood, mat_glass):
    """Recessed mullioned medieval window with shutters and warm glowing leaded glass."""
    R = Euler((0, 0, rot_z), 'XYZ').to_matrix()
    def p(lx, ly, lz):
        return Vector(pos) + R @ Vector((lx, ly, lz))

    # Glowing glass pane
    add_box(bm, p(0, 0.02, 0), (w - 0.16, 0.05, h - 0.16), mat_idx=mat_glass, rot_euler=(0, 0, rot_z))
    # Outer timber frame
    t = 0.10
    add_box(bm, p(0, 0.06, h * 0.5), (w + 0.12, 0.16, t), mat_idx=mat_wood, rot_euler=(0, 0, rot_z))
    add_box(bm, p(0, 0.08, -h * 0.5), (w + 0.20, 0.22, t * 1.3), mat_idx=mat_wood, rot_euler=(0, 0, rot_z))
    add_box(bm, p(-w * 0.5, 0.06, 0), (t, 0.16, h), mat_idx=mat_wood, rot_euler=(0, 0, rot_z))
    add_box(bm, p(w * 0.5, 0.06, 0), (t, 0.16, h), mat_idx=mat_wood, rot_euler=(0, 0, rot_z))
    # Cross mullions
    add_box(bm, p(0, 0.06, 0), (0.05, 0.08, h - 0.12), mat_idx=mat_wood, rot_euler=(0, 0, rot_z))
    add_box(bm, p(0, 0.06, 0), (w - 0.12, 0.08, 0.05), mat_idx=mat_wood, rot_euler=(0, 0, rot_z))
    # Open side shutters
    sh_w = w * 0.42
    add_box(bm, p(-w * 0.5 - sh_w * 0.5 - 0.05, 0.08, 0), (sh_w, 0.06, h - 0.08), mat_idx=mat_wood, rot_euler=(0, 0, rot_z))
    add_box(bm, p(w * 0.5 + sh_w * 0.5 + 0.05, 0.08, 0), (sh_w, 0.06, h - 0.08), mat_idx=mat_wood, rot_euler=(0, 0, rot_z))


def build_medieval_house(filename, width=6.2, depth=7.6, h1=3.0, h2=2.8, ridge_h=3.2, is_tavern=False):
    clear_scene()
    mat_stone = make_mat("MAT_StoneWall", (0.42, 0.39, 0.35), roughness=0.88)
    mat_plaster = make_mat("MAT_Plaster", (0.76, 0.70, 0.58), roughness=0.90)
    mat_wood = make_mat("MAT_AgedWood", (0.24, 0.16, 0.10), roughness=0.80)
    mat_roof = make_mat("MAT_RoofTiles", (0.46, 0.24, 0.17) if not is_tavern else (0.34, 0.22, 0.18), roughness=0.82)
    mat_glass = make_mat("MAT_WarmGlass", (1.0, 0.76, 0.38), roughness=0.18, emission=(1.0, 0.68, 0.26), emission_strength=2.2)
    mat_iron = make_mat("MAT_DarkIron", (0.14, 0.14, 0.16), roughness=0.45, metallic=0.85)
    mat_banner = make_mat("MAT_BannerNavy", (0.06, 0.12, 0.20), roughness=0.85)
    mat_teal = make_mat("MAT_SmartTeal", (0.024, 0.698, 0.698), roughness=0.35, metallic=0.3, emission=(0.024, 0.698, 0.698), emission_strength=0.9)
    mats = [mat_stone, mat_plaster, mat_wood, mat_roof, mat_glass, mat_iron, mat_banner, mat_teal]

    bm = bmesh.new()

    # Ground-floor stone foundation + stepped plinth
    add_box(bm, (0, 0, 0.25), (width + 0.36, depth + 0.36, 0.50), mat_idx=0, bevel_width=0.04)
    add_box(bm, (0, 0, h1 * 0.5), (width, depth, h1), mat_idx=0)

    # Corner stone quoins
    for sx in (-1, 1):
        for sy in (-1, 1):
            for i in range(5):
                z = 0.55 + i * 0.55
                add_box(bm, (sx * (width * 0.5 - 0.05), sy * (depth * 0.5 - 0.05), z), (0.38, 0.38, 0.32), mat_idx=0, bevel_width=0.02)

    # Second floor overhanging (jettied) plaster box
    w2 = width + 0.55
    d2 = depth + 0.55
    add_box(bm, (0, 0, h1 + h2 * 0.5), (w2, d2, h2), mat_idx=1)

    # Corbel brackets under overhang
    for side in (-1, 1):
        for i in range(4):
            y = -depth * 0.38 + i * (depth * 0.76 / 3)
            add_box(bm, (side * (width * 0.5 + 0.12), y, h1 - 0.18), (0.36, 0.20, 0.38), mat_idx=2, rot_euler=(0, side * 0.35, 0))
        for i in range(3):
            x = -width * 0.35 + i * (width * 0.35)
            add_box(bm, (x, side * (depth * 0.5 + 0.12), h1 - 0.18), (0.20, 0.36, 0.38), mat_idx=2, rot_euler=(-side * 0.35, 0, 0))

    # Half-timbered exposed beams on 2nd floor
    beam_t = 0.18
    # Horizontal sill & wall-plate beams
    for z in (h1 + 0.09, h1 + h2 * 0.5, h1 + h2 - 0.09):
        add_box(bm, (0, d2 * 0.5 + 0.03, z), (w2 + 0.12, beam_t, beam_t), mat_idx=2)
        add_box(bm, (0, -d2 * 0.5 - 0.03, z), (w2 + 0.12, beam_t, beam_t), mat_idx=2)
        add_box(bm, (w2 * 0.5 + 0.03, 0, z), (beam_t, d2 + 0.12, beam_t), mat_idx=2)
        add_box(bm, (-w2 * 0.5 - 0.03, 0, z), (beam_t, d2 + 0.12, beam_t), mat_idx=2)

    # Vertical posts & diagonal braces
    for sy in (-1, 1):
        for i in range(5):
            x = -w2 * 0.5 + i * (w2 / 4.0)
            add_box(bm, (x, sy * (d2 * 0.5 + 0.03), h1 + h2 * 0.5), (beam_t, beam_t, h2), mat_idx=2)
        # Diagonal braces at corners
        for sx in (-1, 1):
            add_box(bm, (sx * (w2 * 0.38), sy * (d2 * 0.5 + 0.03), h1 + h2 * 0.25),
                    (beam_t * 0.85, beam_t * 0.9, h2 * 0.62), mat_idx=2, rot_euler=(0, sx * 0.65, 0))

    for sx in (-1, 1):
        for i in range(5):
            y = -d2 * 0.5 + i * (d2 / 4.0)
            add_box(bm, (sx * (w2 * 0.5 + 0.03), y, h1 + h2 * 0.5), (beam_t, beam_t, h2), mat_idx=2)

    # Gable end triangles (front & back along Y)
    steps = 8
    for sy in (-1, 1):
        for s in range(steps):
            frac = s / steps
            next_frac = (s + 1) / steps
            cw = w2 * (1.0 - frac)
            cz = h1 + h2 + ridge_h * (frac + next_frac) * 0.5
            ch = ridge_h / steps + 0.05
            add_box(bm, (0, sy * (d2 * 0.5 - 0.05), cz), (cw, 0.24, ch), mat_idx=1)
        # Central king post
        add_box(bm, (0, sy * (d2 * 0.5 + 0.03), h1 + h2 + ridge_h * 0.48), (beam_t, beam_t, ridge_h * 0.92), mat_idx=2)

    # Tiled roof with individual modeled tiles
    add_tiled_roof(bm, w2, d2, h1 + h2 - 0.05, ridge_h, overhang=0.65, mat_tile=3, mat_wood=2)

    # Stone chimney
    ch_x = w2 * 0.28
    ch_y = -d2 * 0.22
    ch_h = ridge_h + 1.4
    add_box(bm, (ch_x, ch_y, h1 + h2 + ch_h * 0.45), (0.92, 0.92, ch_h), mat_idx=0, bevel_width=0.03)
    add_box(bm, (ch_x, ch_y, h1 + h2 + ch_h * 0.95), (1.12, 1.12, 0.22), mat_idx=0, bevel_width=0.02)

    # Front wooden arched door (+Y face)
    door_w = 1.65 if is_tavern else 1.22
    door_h = 2.35 if is_tavern else 2.10
    add_box(bm, (0, depth * 0.5 + 0.06, door_h * 0.5), (door_w + 0.34, 0.28, door_h + 0.22), mat_idx=0, bevel_width=0.04)
    add_box(bm, (0, depth * 0.5 + 0.08, door_h * 0.5), (door_w, 0.16, door_h), mat_idx=2)
    # Iron hinges & ring handle
    for hz in (0.65, 1.55):
        add_box(bm, (-door_w * 0.30, depth * 0.5 + 0.17, hz), (door_w * 0.42, 0.04, 0.08), mat_idx=5)
    add_box(bm, (door_w * 0.32, depth * 0.5 + 0.19, 1.05), (0.14, 0.06, 0.16), mat_idx=5)
    # Doorstep
    add_box(bm, (0, depth * 0.5 + 0.45, 0.12), (door_w + 0.7, 0.85, 0.24), mat_idx=0, bevel_width=0.03)

    # Windows
    add_window(bm, (-w2 * 0.26, d2 * 0.5 + 0.02, h1 + h2 * 0.52), 0.0, 1.15, 1.35, 2, 4)
    add_window(bm, (w2 * 0.26, d2 * 0.5 + 0.02, h1 + h2 * 0.52), 0.0, 1.15, 1.35, 2, 4)
    add_window(bm, (w2 * 0.5 + 0.02, 0.0, h1 + h2 * 0.52), math.pi * 0.5, 1.15, 1.35, 2, 4)
    add_window(bm, (-w2 * 0.5 - 0.02, 0.0, -math.pi * 0.5), -math.pi * 0.5, 1.15, 1.35, 2, 4)
    if is_tavern:
        # Ground floor tavern windows
        add_window(bm, (-width * 0.30, depth * 0.5 + 0.02, 1.55), 0.0, 1.35, 1.25, 2, 4)
        add_window(bm, (width * 0.30, depth * 0.5 + 0.02, 1.55), 0.0, 1.35, 1.25, 2, 4)
        # Hanging tavern wrought-iron sign + Ordem do Saber teal emblem
        add_box(bm, (width * 0.35, depth * 0.5 + 0.75, h1 + 0.15), (0.08, 1.45, 0.08), mat_idx=5)
        add_box(bm, (width * 0.35, depth * 0.5 + 1.15, h1 - 0.55), (0.10, 0.95, 1.05), mat_idx=2, bevel_width=0.02)
        add_box(bm, (width * 0.35, depth * 0.5 + 1.15, h1 - 0.55), (0.14, 0.55, 0.55), mat_idx=7)
        # Ordem do Saber hanging banner next to entrance
        add_box(bm, (-width * 0.38, depth * 0.5 + 0.45, h1 + 0.25), (0.95, 0.08, 0.08), mat_idx=5)
        add_box(bm, (-width * 0.38, depth * 0.5 + 0.45, h1 - 0.85), (0.82, 0.04, 2.05), mat_idx=6)
        add_box(bm, (-width * 0.38, depth * 0.5 + 0.48, h1 - 0.65), (0.42, 0.03, 0.42), mat_idx=7)
    else:
        # Ground floor window on one side
        add_window(bm, (width * 0.26, depth * 0.5 + 0.02, 1.55), 0.0, 1.05, 1.10, 2, 4)

    finalize_mesh(os.path.splitext(filename)[0], bm, mats, smooth=False)
    export_glb(os.path.join(OUT_BUILDINGS, filename))


def build_gate():
    """Fortified Stone Gatehouse with separate animated left/right oak doors & glowing turquoise seal."""
    clear_scene()
    mat_stone = make_mat("MAT_StoneWall", (0.38, 0.36, 0.33), roughness=0.88)
    mat_wood = make_mat("MAT_AgedWood", (0.20, 0.13, 0.08), roughness=0.78)
    mat_iron = make_mat("MAT_DarkIron", (0.12, 0.13, 0.15), roughness=0.40, metallic=0.88)
    mat_teal = make_mat("MAT_SmartTeal", (0.024, 0.698, 0.698), roughness=0.25, metallic=0.4, emission=(0.024, 0.698, 0.698), emission_strength=2.4)
    mat_banner = make_mat("MAT_BannerNavy", (0.06, 0.12, 0.20), roughness=0.85)
    mats = [mat_stone, mat_wood, mat_iron, mat_teal, mat_banner]

    # 1. Static Gatehouse Frame
    bm = bmesh.new()
    # Two flanking stone towers
    for sx in (-1, 1):
        add_box(bm, (sx * 4.2, 0, 3.6), (2.8, 3.2, 7.2), mat_idx=0, bevel_width=0.05)
        add_box(bm, (sx * 4.2, 0, 0.4), (3.2, 3.6, 0.8), mat_idx=0, bevel_width=0.05)
        # Crenelations on tower top
        for cx in (-0.95, 0.0, 0.95):
            for cy in (-1.15, 1.15):
                add_box(bm, (sx * 4.2 + cx, cy, 7.55), (0.62, 0.55, 0.72), mat_idx=0, bevel_width=0.02)
        # Hanging banners of Ordem do Saber
        add_box(bm, (sx * 4.2, 1.72, 4.9), (1.3, 0.10, 0.10), mat_idx=2)
        add_box(bm, (sx * 4.2, 1.72, 3.55), (1.1, 0.05, 2.55), mat_idx=4)
        add_box(bm, (sx * 4.2, 1.76, 3.75), (0.52, 0.04, 0.52), mat_idx=3)

    # Overhead stone arch bridge + battlements
    add_box(bm, (0, 0, 5.85), (5.8, 2.8, 1.7), mat_idx=0, bevel_width=0.04)
    for cx in (-2.0, -1.0, 0.0, 1.0, 2.0):
        add_box(bm, (cx, 1.15, 7.05), (0.58, 0.48, 0.72), mat_idx=0, bevel_width=0.02)
        add_box(bm, (cx, -1.15, 7.05), (0.58, 0.48, 0.72), mat_idx=0, bevel_width=0.02)
    finalize_mesh("GateFrame", bm, mats)

    # 2. Left Gate Door (pivoted at x = -2.75)
    for side_name, sx in (("GateDoorLeft", -1), ("GateDoorRight", 1)):
        bm_d = bmesh.new()
        # Door leaf offset so origin is at hinge
        leaf_cx = -sx * 1.36
        add_box(bm_d, (leaf_cx, 0, 2.45), (2.70, 0.28, 4.90), mat_idx=1, bevel_width=0.02)
        # Iron reinforcement bands
        for bz in (0.7, 2.45, 4.2):
            add_box(bm_d, (leaf_cx, 0.16, bz), (2.62, 0.05, 0.16), mat_idx=2)
            add_box(bm_d, (leaf_cx, -0.16, bz), (2.62, 0.05, 0.16), mat_idx=2)
        obj_d = finalize_mesh(side_name, bm_d, mats)
        obj_d.location = (sx * 2.75, 0, 0)

    # 3. Glowing Runic Seal (hidden once unlocked)
    bm_s = bmesh.new()
    # Scales of Justice emblem floating in front of closed gate
    add_box(bm_s, (0, 0.26, 2.8), (0.12, 0.08, 1.35), mat_idx=3)
    add_box(bm_s, (0, 0.26, 3.35), (1.40, 0.08, 0.10), mat_idx=3)
    add_box(bm_s, (-0.65, 0.26, 2.85), (0.42, 0.08, 0.10), mat_idx=3)
    add_box(bm_s, (0.65, 0.26, 2.85), (0.42, 0.08, 0.10), mat_idx=3)
    add_box(bm_s, (0, 0.26, 2.15), (0.75, 0.08, 0.12), mat_idx=3)
    finalize_mesh("RuneSeal", bm_s, mats)

    export_glb(os.path.join(OUT_BUILDINGS, "portao_privacidade.glb"))


def build_sword(filename, evolved=False):
    clear_scene()
    mat_steel = make_mat("MAT_BladeSteel", (0.74, 0.77, 0.82) if not evolved else (0.86, 0.90, 0.95), roughness=0.22 if evolved else 0.34, metallic=0.95)
    mat_guard = make_mat("MAT_Guard", (0.28, 0.27, 0.26) if not evolved else (0.78, 0.62, 0.26), roughness=0.35, metallic=0.90)
    mat_grip = make_mat("MAT_GripLeather", (0.20, 0.11, 0.07) if not evolved else (0.06, 0.14, 0.22), roughness=0.78, metallic=0.05)
    mat_teal = make_mat("MAT_SmartTeal", (0.024, 0.698, 0.698), roughness=0.18, metallic=0.45, emission=(0.024, 0.698, 0.698), emission_strength=3.2 if evolved else 0.0)
    mats = [mat_steel, mat_guard, mat_grip, mat_teal]

    bm = bmesh.new()
    # Grip (origin at center of grip so it fits hand bone naturally, blade along +Z)
    add_box(bm, (0, 0, -0.02), (0.036, 0.046, 0.24), mat_idx=2, bevel_width=0.008)
    # Pommel
    add_box(bm, (0, 0, -0.17), (0.072, 0.060, 0.072), mat_idx=1, bevel_width=0.015)
    if evolved:
        add_box(bm, (0, 0, -0.17), (0.042, 0.070, 0.042), mat_idx=3, bevel_width=0.006)
    # Crossguard
    guard_w = 0.32 if evolved else 0.24
    add_box(bm, (0, 0, 0.12), (guard_w, 0.044, 0.036), mat_idx=1, bevel_width=0.007)
    if evolved:
        # Swept quillons + central glowing turquoise emblem
        add_box(bm, (-0.17, 0, 0.155), (0.07, 0.034, 0.05), mat_idx=1, rot_euler=(0, 0.45, 0), bevel_width=0.006)
        add_box(bm, (0.17, 0, 0.155), (0.07, 0.034, 0.05), mat_idx=1, rot_euler=(0, -0.45, 0), bevel_width=0.006)
        add_box(bm, (0, 0, 0.12), (0.06, 0.056, 0.06), mat_idx=3, bevel_width=0.008)

    # Tapered diamond-section blade (built in 4 tapered segments + sharp tip)
    blade_len = 1.08 if evolved else 0.92
    segs = 5
    for i in range(segs):
        t0 = i / segs
        t1 = (i + 1) / segs
        z_mid = 0.14 + (t0 + t1) * 0.5 * blade_len
        seg_h = blade_len / segs + 0.005
        w = (0.068 if evolved else 0.058) * (1.0 - t0 * 0.55)
        thick = 0.016 * (1.0 - t0 * 0.35)
        add_box(bm, (0, 0, z_mid), (w, thick, seg_h), mat_idx=0, bevel_width=0.004)
    # Pointed tip
    add_box(bm, (0, 0, 0.14 + blade_len + 0.06), (0.022, 0.009, 0.13), mat_idx=0, bevel_width=0.004)

    if evolved:
        # Glowing turquoise fuller runes along lower blade
        for rz in (0.28, 0.42, 0.56, 0.70):
            add_box(bm, (0, 0, rz), (0.014, 0.020, 0.085), mat_idx=3, bevel_width=0.002)

    finalize_mesh(os.path.splitext(filename)[0], bm, mats, smooth=True)
    export_glb(os.path.join(OUT_WEAPONS, filename))


def build_shield():
    clear_scene()
    mat_navy = make_mat("MAT_ShieldNavy", (0.06, 0.11, 0.19), roughness=0.55, metallic=0.20)
    mat_rim = make_mat("MAT_ShieldRim", (0.48, 0.46, 0.42), roughness=0.35, metallic=0.88)
    mat_teal = make_mat("MAT_SmartTeal", (0.024, 0.698, 0.698), roughness=0.25, metallic=0.40, emission=(0.024, 0.698, 0.698), emission_strength=1.1)
    mat_wood = make_mat("MAT_AgedWood", (0.24, 0.16, 0.10), roughness=0.82)
    mats = [mat_navy, mat_rim, mat_teal, mat_wood]

    bm = bmesh.new()
    # Heater kite shield body (upper broad + lower tapered)
    add_box(bm, (0, 0, 0.14), (0.56, 0.05, 0.42), mat_idx=0, bevel_width=0.015)
    add_box(bm, (0, 0, -0.18), (0.42, 0.048, 0.30), mat_idx=0, bevel_width=0.015)
    add_box(bm, (0, 0, -0.36), (0.22, 0.044, 0.16), mat_idx=0, bevel_width=0.012)
    # Iron rim & central boss
    add_box(bm, (0, 0.02, 0.34), (0.60, 0.06, 0.045), mat_idx=1, bevel_width=0.008)
    add_box(bm, (-0.28, 0.015, 0.10), (0.045, 0.06, 0.48), mat_idx=1, bevel_width=0.008)
    add_box(bm, (0.28, 0.015, 0.10), (0.045, 0.06, 0.48), mat_idx=1, bevel_width=0.008)
    # Embossed Scales of Justice emblem in Smart3 turquoise
    add_box(bm, (0, 0.036, 0.06), (0.035, 0.02, 0.36), mat_idx=2)
    add_box(bm, (0, 0.036, 0.20), (0.34, 0.02, 0.03), mat_idx=2)
    add_box(bm, (-0.15, 0.036, 0.07), (0.11, 0.02, 0.03), mat_idx=2)
    add_box(bm, (0.15, 0.036, 0.07), (0.11, 0.02, 0.03), mat_idx=2)
    add_box(bm, (0, 0.036, -0.11), (0.18, 0.02, 0.035), mat_idx=2)
    # Wooden handle strap on back
    add_box(bm, (0, -0.06, 0.05), (0.06, 0.08, 0.24), mat_idx=3)

    finalize_mesh("escudo_iniciacao", bm, mats, smooth=True)
    export_glb(os.path.join(OUT_WEAPONS, "escudo_iniciacao.glb"))


if __name__ == "__main__":
    build_medieval_house("medieval_house_a.glb", width=6.2, depth=7.4, h1=3.0, h2=2.8, ridge_h=3.2, is_tavern=False)
    build_medieval_house("medieval_house_b.glb", width=5.6, depth=6.6, h1=2.8, h2=2.6, ridge_h=3.0, is_tavern=False)
    build_medieval_house("taverna_codice.glb", width=8.4, depth=9.2, h1=3.4, h2=3.1, ridge_h=3.6, is_tavern=True)
    build_gate()
    build_sword("espada_iniciacao.glb", evolved=False)
    build_sword("espada_conhecimento.glb", evolved=True)
    build_shield()
    print("ALL ARCHITECTURE & WEAPON GLBS GENERATED SUCCESSFULLY.")
