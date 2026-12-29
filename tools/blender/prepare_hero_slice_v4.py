"""
v4.0 Hero Street Slice — Blender 4.0 Asset Preparation & Grounding Pipeline.
Normalizes real physical scale (meters), grounds origins cleanly at z=0, removes
pedestal bases, generates a 3D-displaced cobblestone street mesh and misty alpine
mountain backdrop, and exports production-ready GLBs into assets/hero_v4/.
"""
import bpy
import bmesh
import math
import os
from mathutils import Vector, Matrix

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
HERO_DIR = os.path.join(ROOT, "assets", "hero_v4")
CHARS_DIR = os.path.join(ROOT, "assets", "characters")
os.makedirs(HERO_DIR, exist_ok=True)


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def get_bounds(objs):
    min_v = Vector((1e9, 1e9, 1e9))
    max_v = Vector((-1e9, -1e9, -1e9))
    for o in objs:
        if o.type != 'MESH':
            continue
        for c in o.bound_box:
            wc = o.matrix_world @ Vector(c)
            min_v.x = min(min_v.x, wc.x); min_v.y = min(min_v.y, wc.y); min_v.z = min(min_v.z, wc.z)
            max_v.x = max(max_v.x, wc.x); max_v.y = max(max_v.y, wc.y); max_v.z = max(max_v.z, wc.z)
    return min_v, max_v


def normalize_and_export(src_path, dst_path, target_height=None, target_max_dim=None,
                         rot_z_deg=0.0, strip_pedestal_z=None, add_root_anims=False):
    clear()
    bpy.ops.import_scene.gltf(filepath=src_path)
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    if not meshes:
        print("EMPTY:", src_path)
        return

    # Optional: remove circular display pedestal at bottom of model (e.g., enemy_knight)
    if strip_pedestal_z is not None:
        min_v, max_v = get_bounds(meshes)
        cut_z = min_v.z + strip_pedestal_z * (max_v.z - min_v.z)
        for m in meshes:
            bm = bmesh.new()
            bm.from_mesh(m.data)
            inv = m.matrix_world.inverted()
            to_del = [v for v in bm.verts if (m.matrix_world @ v.co).z < cut_z]
            if to_del:
                bmesh.ops.delete(bm, geom=to_del, context='VERTS')
            bm.to_mesh(m.data)
            bm.free()

    # Join into single clean mesh for optimal draw calls & clean transform normalization
    bpy.ops.object.select_all(action='DESELECT')
    for m in meshes:
        m.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if len(meshes) > 1:
        bpy.ops.object.join()
    obj = bpy.context.active_object
    obj.name = os.path.splitext(os.path.basename(dst_path))[0]

    min_v, max_v = get_bounds([obj])
    dims = max_v - min_v
    if target_height is not None and dims.z > 0.001:
        sc = target_height / dims.z
    elif target_max_dim is not None:
        sc = target_max_dim / max(dims.x, dims.y, dims.z, 0.001)
    else:
        sc = 1.0

    obj.scale = (sc, sc, sc)
    bpy.ops.object.transform_apply(scale=True)

    if abs(rot_z_deg) > 0.01:
        obj.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))
        bpy.ops.object.transform_apply(rotation=True)

    # Center X/Y and ground bottom strictly at Z = 0
    min_v, max_v = get_bounds([obj])
    cx = (min_v.x + max_v.x) * 0.5
    cy = (min_v.y + max_v.y) * 0.5
    obj.location = (-cx, -cy, -min_v.z)
    bpy.ops.object.transform_apply(location=True)

    # Optional subtle grounded locomotion/combat animation tracks on character root (zero T-pose!)
    if add_root_anims:
        def make_clip(name, keys):
            act = bpy.data.actions.new(name=name)
            act.use_fake_user = True
            obj.animation_data_create()
            obj.animation_data.action = act
            for frame, (loc, rot_d) in sorted(keys.items()):
                obj.location = loc
                obj.rotation_euler = tuple(math.radians(a) for a in rot_d)
                obj.keyframe_insert(data_path="location", frame=frame)
                obj.keyframe_insert(data_path="rotation_euler", frame=frame)
            tr = obj.animation_data.nla_tracks.new()
            tr.name = name
            tr.strips.new(name, 1, act)

        make_clip("Idle", {
            1:  ((0, 0, 0.0),   (0, 0, 0)),
            24: ((0, 0, 0.018), (0.8, 0, 1.2)),
            48: ((0, 0, 0.0),   (0, 0, 0)),
        })
        make_clip("Walk", {
            1:  ((0, 0, 0.0),  (2.5, -2.0, -3.5)),
            10: ((0, 0, 0.045),(3.5, 0.0, 0.0)),
            20: ((0, 0, 0.0),  (2.5, 2.0, 3.5)),
            30: ((0, 0, 0.045),(3.5, 0.0, 0.0)),
            40: ((0, 0, 0.0),  (2.5, -2.0, -3.5)),
        })
        make_clip("Run", {
            1:  ((0, 0, 0.0),  (7.0, -3.5, -5.0)),
            8:  ((0, 0, 0.075),(8.5, 0.0, 0.0)),
            16: ((0, 0, 0.0),  (7.0, 3.5, 5.0)),
            24: ((0, 0, 0.075),(8.5, 0.0, 0.0)),
            32: ((0, 0, 0.0),  (7.0, -3.5, -5.0)),
        })
        make_clip("AttackLight", {
            1:  ((0, 0, 0),    (0, 0, -18)),
            7:  ((0, -0.22, 0.03), (8, 0, 26)),
            16: ((0, 0, 0),    (0, 0, 0)),
        })
        make_clip("AttackHeavy", {
            1:  ((0, 0.1, 0),  (-8, 0, -24)),
            10: ((0, -0.35, 0.05), (14, 0, 32)),
            22: ((0, 0, 0),    (0, 0, 0)),
        })
        make_clip("Block", {
            1:  ((0, 0.06, -0.04), (-4, 0, 14)),
            16: ((0, 0.06, -0.04), (-4, 0, 14)),
        })
        make_clip("Talk", {
            1:  ((0, 0, 0),     (0, 0, -3)),
            16: ((0, 0, 0.02),  (2, 0, 4)),
            32: ((0, 0, 0),     (0, 0, -3)),
        })
        obj.location = (0, 0, 0)
        obj.rotation_euler = (0, 0, 0)

    bpy.ops.export_scene.gltf(
        filepath=dst_path,
        export_format='GLB',
        export_yup=True,
        export_normals=True,
        export_texcoords=True,
        export_materials='EXPORT',
        export_animations=add_root_anims,
        export_nla_strips=add_root_anims,
    )
    min2, max2 = get_bounds([obj])
    d2 = max2 - min2
    print(f"READY: {os.path.relpath(dst_path, ROOT)} | dims=({d2.x:.2f},{d2.y:.2f},{d2.z:.2f})m | {os.path.getsize(dst_path)//1024} KB")


def build_displaced_cobble_street():
    """High-detail 3D displaced cobblestone street with wheel ruts and drainage crown."""
    clear()
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=48, y_segments=120, size=1.0)
    # Stretch to 14m wide x 68m long
    uv = bm.loops.layers.uv.verify()
    for v in bm.verts:
        wx = v.co.x * 7.0
        wy = v.co.y * 34.0
        # Subtle medieval road crown + two worn cart-wheel ruts + organic stone undulation
        crown = 0.07 * max(0.0, 1.0 - (wx / 6.5) ** 2)
        rut = -0.045 * (math.exp(-((wx - 2.1) ** 2) / 0.45) + math.exp(-((wx + 2.1) ** 2) / 0.45))
        micro = 0.018 * math.sin(wx * 2.7 + wy * 1.9) * math.cos(wy * 2.3 - wx * 1.4)
        v.co = Vector((wx, wy, crown + rut + micro))

    for f in bm.faces:
        f.smooth = True
        for l in f.loops:
            l[uv].uv = (l.vert.co.x * 0.32, l.vert.co.y * 0.32)

    mat = bpy.data.materials.new("MAT_CobbleStreet3D")
    mat.use_nodes = True
    mesh = bpy.data.meshes.new("cobble_street_3d")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new("cobble_street_3d", mesh)
    bpy.context.collection.objects.link(obj)
    out = os.path.join(HERO_DIR, "cobble_street_3d.glb")
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True)
    print("EXPORTED 3D COBBLE STREET:", out, os.path.getsize(out) // 1024, "KB")


def build_alpine_mountain_backdrop():
    """Detailed displaced snowy/rocky alpine mountain range positioned behind the north gate (-Z in glTF)."""
    clear()
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=96, y_segments=32, size=1.0)
    uv = bm.loops.layers.uv.verify()
    color_layer = bm.loops.layers.color.new("Col")
    for v in bm.verts:
        nx = v.co.x  # -1..1
        ny = v.co.y  # -1..1
        wx = nx * 145.0
        # Blender +Y exports to glTF -Z (North, behind the Gatehouse at z=-22)
        wy = 46.0 + (ny + 1.0) * 48.0
        # Taper smoothly from ground (-1.5m) at front edge up to dramatic peaks
        front_fade = max(0.0, min(1.0, (ny + 0.92) * 1.6))
        back_fade = max(0.25, min(1.0, (1.08 - ny) * 2.0))
        ridge = (
            28.0
            + 16.0 * math.sin(nx * 3.8 + 0.6)
            + 10.5 * math.cos(nx * 8.5 - 0.5)
            + 6.0 * math.sin(nx * 18.0 + ny * 5.0)
            + 2.8 * math.cos(nx * 34.0 - ny * 10.0)
        )
        # Central-right peak at x~10 for the Hilltop Castle perch
        castle_hill = 14.0 * math.exp(-((wx - 12.0) ** 2) / 420.0) * math.exp(-((ny + 0.15) ** 2) / 0.35)
        wz = -2.0 + (ridge + castle_hill) * front_fade * back_fade
        if ny <= -0.95:
            wz = -3.0
        v.co = Vector((wx, wy, wz))

    for f in bm.faces:
        f.smooth = True
        for l in f.loops:
            h = l.vert.co.z
            l[uv].uv = (l.vert.co.x * 0.03, h * 0.04)
            # Alpine elevation coloring: forest foothills -> rocky slate -> snow-dusted peaks
            if h < 10.0:
                col = (0.20, 0.26, 0.19, 1.0)
            elif h < 26.0:
                t = (h - 10.0) / 16.0
                col = (0.20 + 0.18 * t, 0.26 + 0.13 * t, 0.19 + 0.24 * t, 1.0)
            else:
                t = min(1.0, (h - 26.0) / 14.0)
                col = (0.38 + 0.44 * t, 0.39 + 0.45 * t, 0.43 + 0.45 * t, 1.0)
            l[color_layer] = col

    mat = bpy.data.materials.new("MAT_AlpineMountain")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    vcol = nt.nodes.new("ShaderNodeVertexColor")
    vcol.layer_name = "Col"
    nt.links.new(vcol.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.94

    mesh = bpy.data.meshes.new("alpine_vista")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new("alpine_vista", mesh)
    bpy.context.collection.objects.link(obj)
    out = os.path.join(HERO_DIR, "alpine_vista.glb")
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True)
    print("EXPORTED ALPINE VISTA:", out, os.path.getsize(out) // 1024, "KB")


if __name__ == "__main__":
    # 1. Hero Characters (real sculpted medieval knight, enemy knight, and innkeeper — ZERO T-pose!)
    normalize_and_export(
        os.path.join(HERO_DIR, "warrior_knight.glb"),
        os.path.join(CHARS_DIR, "guerreiro_ordem.glb"),
        target_height=1.86, rot_z_deg=180.0, add_root_anims=True,
    )
    normalize_and_export(
        os.path.join(HERO_DIR, "enemy_knight.glb"),
        os.path.join(CHARS_DIR, "sentinela_inimigo.glb"),
        target_height=1.90, rot_z_deg=180.0, strip_pedestal_z=0.020, add_root_anims=True,
    )
    normalize_and_export(
        os.path.join(HERO_DIR, "npc_innkeeper.glb"),
        os.path.join(CHARS_DIR, "mestre_aldric.glb"),
        target_height=1.78, rot_z_deg=0.0, add_root_anims=True,
    )
    # 2. Hero Architecture & Street Props
    normalize_and_export(
        os.path.join(HERO_DIR, "tavern_hero.glb"),
        os.path.join(HERO_DIR, "tavern_ready.glb"),
        target_height=9.8,
    )
    normalize_and_export(
        os.path.join(HERO_DIR, "house_hero_1.glb"),
        os.path.join(HERO_DIR, "house1_ready.glb"),
        target_height=9.2,
    )
    normalize_and_export(
        os.path.join(HERO_DIR, "house_hero_2.glb"),
        os.path.join(HERO_DIR, "house2_ready.glb"),
        target_height=6.2,
    )
    normalize_and_export(
        os.path.join(HERO_DIR, "gatehouse_hero.glb"),
        os.path.join(HERO_DIR, "gatehouse_ready.glb"),
        target_height=12.5,
    )
    normalize_and_export(
        os.path.join(HERO_DIR, "wooden_cart.glb"),
        os.path.join(HERO_DIR, "cart_ready.glb"),
        target_max_dim=2.5,
    )
    # 3. 3D Displaced Cobblestone Street + Detailed Alpine Mountain Vista
    build_displaced_cobble_street()
    build_alpine_mountain_backdrop()
    print("ALL V4.0 HERO SLICE ASSETS PREPARED.")
