"""
Blender 4.0 — Hero Characters v4.1:
1. Full 21-bone articulated humanoid + 3-bone flowing cape skeleton on the CC0 sculpted knight (guerreiro_ordem.glb)
2. Darkened blackened-steel plate armor PBR + custom sculpted crimson wool cloak with crisp golden
   Ordem do Saber Scales of Justice emblem on the back (matching referencia_oficial_usuario.jpg)
3. Real articulated skeletal animations (Idle, Walk, Run, Sprint, Jump, AttackLight, AttackHeavy,
   Block, Dodge, Hit, Victory) with proper limb stride, hip sway, arm swing, and cape follow-through
4. Articulated humanoid skeletal rigs + animations for sentinela_inimigo.glb and mestre_aldric.glb
"""
import math
import os
import bpy
import bmesh
from mathutils import Vector, Euler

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


def create_crimson_emblem_texture(out_path):
    """Generates a 1024x1024 rich woven crimson cloak texture with the golden Scales of Justice emblem."""
    if os.path.exists(out_path):
        return out_path
    import numpy as np
    from PIL import Image, ImageDraw

    W, H = 1024, 1024
    rng = np.random.default_rng(42)
    # Deep medieval crimson wool base with subtle woven fabric noise and edge weathering
    base = np.zeros((H, W, 3), dtype=np.float32)
    base[:, :, 0] = 108.0
    base[:, :, 1] = 20.0
    base[:, :, 2] = 24.0
    # Subtle weave & vertical cloth folds shading
    y_grid, x_grid = np.mgrid[0:H, 0:W]
    weave = (np.sin(x_grid * 0.7) * 3.0 + np.sin(y_grid * 0.7) * 3.0)
    folds = np.sin(x_grid / W * math.pi * 7.0) * 14.0
    hem_mud = np.clip((y_grid - H * 0.78) / (H * 0.22), 0.0, 1.0)
    noise = rng.normal(0.0, 4.5, (H, W))

    for c, mul in enumerate([1.0, 0.35, 0.32]):
        base[:, :, c] += (weave + folds + noise) * mul
    # Darken & dust lower hem
    base[:, :, 0] = base[:, :, 0] * (1.0 - 0.38 * hem_mud) + 42.0 * hem_mud
    base[:, :, 1] = base[:, :, 1] * (1.0 - 0.30 * hem_mud) + 34.0 * hem_mud
    base[:, :, 2] = base[:, :, 2] * (1.0 - 0.30 * hem_mud) + 28.0 * hem_mud

    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB")
    draw = ImageDraw.Draw(img)

    # Ornate golden border along lower hem
    gold = (218, 172, 68)
    gold_dark = (158, 118, 38)
    draw.rectangle([0, int(H * 0.91), W, int(H * 0.925)], fill=gold)
    draw.rectangle([0, int(H * 0.932), W, int(H * 0.938)], fill=gold_dark)

    # Crisp Golden Scales of Justice emblem centered on upper-middle back (x=512, y=340)
    cx, cy = 512, 345
    # Central pillar & base
    draw.line([(cx, cy - 82), (cx, cy + 88)], fill=gold, width=11)
    draw.polygon([(cx - 42, cy + 92), (cx + 42, cy + 92), (cx + 24, cy + 74), (cx - 24, cy + 74)], fill=gold)
    draw.ellipse([cx - 14, cy - 96, cx + 14, cy - 68], fill=gold)
    # Crossbar
    draw.line([(cx - 108, cy - 48), (cx + 108, cy - 48)], fill=gold, width=10)
    draw.ellipse([cx - 116, cy - 56, cx - 100, cy - 40], fill=gold)
    draw.ellipse([cx + 100, cy - 56, cx + 116, cy - 40], fill=gold)
    # Left & Right hanging chains and pans
    for sx in (-104, 104):
        draw.line([(cx + sx, cy - 46), (cx + sx - 36, cy + 28)], fill=gold, width=5)
        draw.line([(cx + sx, cy - 46), (cx + sx + 36, cy + 28)], fill=gold, width=5)
        draw.chord([cx + sx - 42, cy + 12, cx + sx + 42, cy + 52], 0, 180, fill=gold)
        draw.line([(cx + sx - 42, cy + 32), (cx + sx + 42, cy + 32)], fill=gold_dark, width=4)
    # Subtle golden halo ring around emblem
    draw.ellipse([cx - 145, cy - 135, cx + 145, cy + 135], outline=gold_dark, width=4)

    img.save(out_path, quality=94)
    return out_path


def darken_knight_armor_materials(mesh_obj):
    """Shifts the CC0 knight's bright white surcoat & bright metal toward dark blackened steel + worn leather."""
    for mat in mesh_obj.data.materials:
        if not mat or not mat.use_nodes:
            continue
        nt = mat.node_tree
        bsdf = None
        for n in nt.nodes:
            if n.type == "BSDF_PRINCIPLED":
                bsdf = n
                break
        if not bsdf:
            continue
        # Insert Hue/Saturation/Value node on Base Color to darken bright white surcoat into charcoal-steel armor
        bc = bsdf.inputs["Base Color"]
        if bc.is_linked:
            src_sock = bc.links[0].from_socket
            nt.links.remove(bc.links[0])
            hsv = nt.nodes.new("ShaderNodeHueSaturation")
            hsv.inputs["Saturation"].default_value = 0.88
            hsv.inputs["Value"].default_value = 0.36  # Dark weathered blackened-steel look
            nt.links.new(src_sock, hsv.inputs["Color"])
            nt.links.new(hsv.outputs["Color"], bc)
        else:
            c = bc.default_value
            bc.default_value = (c[0] * 0.36, c[1] * 0.36, c[2] * 0.38, 1.0)
        # Boost metallic & control roughness for realistic dark steel sheen
        bsdf.inputs["Metallic"].default_value = 0.62
        if not bsdf.inputs["Roughness"].is_linked:
            bsdf.inputs["Roughness"].default_value = 0.38


def create_sculpted_crimson_cloak(tex_path):
    """Builds a sculpted medieval draped crimson cloak with shoulder mantle and flowing folds."""
    bm = bmesh.new()
    cols, rows = 18, 22
    verts_grid = []
    for r in range(rows):
        v_frac = r / (rows - 1)  # 0=shoulders (z=1.50), 1=hem (z=0.22)
        z = 1.50 - v_frac * 1.28
        # Width widens naturally from shoulders (0.28m) to flowing hem (0.50m)
        half_w = 0.24 + 0.26 * (v_frac ** 0.85)
        # Cloak drapes cleanly behind the knight's back (facing -Y in Blender -> +Z in glTF? Wait: knight faces -Y)
        # Note: after rot_z_deg=180, knight faces +Y in Blender (-Z in glTF), so BACK is -Y in Blender (+Z in glTF)!
        row_verts = []
        for c in range(cols):
            u_frac = c / (cols - 1)  # 0..1 across width
            u_sym = (u_frac - 0.5) * 2.0  # -1..1
            x = u_sym * half_w
            # Knight faces -Y in Blender (+Z? Wait: after rot_z=180 knight faces -Y, so BACK is +Y!)
            # Wrap slightly around shoulders at top, flare backward (+Y) toward hem
            wrap = -0.14 * (1.0 - v_frac) * (u_sym ** 2)
            drape_back = 0.16 + 0.19 * (v_frac ** 1.1)
            # Natural cloth pleats/folds
            pleat = 0.028 * math.sin(u_sym * math.pi * 3.5) * (0.25 + 0.75 * v_frac)
            y = drape_back + wrap + pleat
            # Slight downward droop at shoulder edges
            z_adj = z - 0.04 * (u_sym ** 2) * (1.0 - v_frac * 0.7)
            row_verts.append(bm.verts.new(Vector((x, y, z_adj))))
        verts_grid.append(row_verts)

    uv_layer = bm.loops.layers.uv.verify()
    for r in range(rows - 1):
        for c in range(cols - 1):
            f = bm.faces.new((
                verts_grid[r][c + 1],
                verts_grid[r][c],
                verts_grid[r + 1][c],
                verts_grid[r + 1][c + 1],
            ))
            f.smooth = True
            u0, u1 = c / (cols - 1), (c + 1) / (cols - 1)
            v0, v1 = 1.0 - r / (rows - 1), 1.0 - (r + 1) / (rows - 1)
            uvs = [(u1, v0), (u0, v0), (u0, v1), (u1, v1)]
            for loop, uv in zip(f.loops, uvs):
                loop[uv_layer].uv = uv

    mesh = bpy.data.meshes.new("OrdemCrimsonCloak")
    bm.to_mesh(mesh)
    bm.free()
    cloak_obj = bpy.data.objects.new("OrdemCrimsonCloak", mesh)
    bpy.context.collection.objects.link(cloak_obj)

    sol = cloak_obj.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness = 0.015
    sol.offset = 1.0
    bpy.context.view_layer.objects.active = cloak_obj
    bpy.ops.object.modifier_apply(modifier="Solidify")

    # Material with crimson woven wool + golden emblem texture
    mat = bpy.data.materials.new("MAT_OrdemCrimsonCloak")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(tex_path)
    tex.image.pack()
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.86
    bsdf.inputs["Metallic"].default_value = 0.06
    cloak_obj.data.materials.append(mat)
    return cloak_obj


def build_humanoid_armature(name, height=1.86, with_cape=False):
    """Creates a clean, game-ready articulated humanoid Armature (+ 3 cape bones on +Y back for hero warrior)."""
    arm_data = bpy.data.armatures.new(name + "_Armature")
    arm_obj = bpy.data.objects.new(name + "_Rig", arm_data)
    bpy.context.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones
    s = height / 1.86

    def add_bone(bname, head, tail, parent=None, connected=False):
        b = eb.new(bname)
        b.head = Vector(head) * s
        b.tail = Vector(tail) * s
        if parent:
            b.parent = eb[parent]
            b.use_connect = connected
        return b

    # Spine chain
    add_bone("Hips", (0, 0, 0.96), (0, 0, 1.12))
    add_bone("Spine", (0, 0, 1.12), (0, 0, 1.32), "Hips", True)
    add_bone("Chest", (0, 0, 1.32), (0, 0, 1.54), "Spine", True)
    add_bone("Neck", (0, 0, 1.54), (0, 0, 1.64), "Chest", True)
    add_bone("Head", (0, 0, 1.64), (0, 0, 1.85), "Neck", True)

    # Arms (matching natural resting warrior pose — NOT T-pose!)
    for side, sx in (("L", -1.0), ("R", 1.0)):
        add_bone(f"Shoulder_{side}", (sx * 0.06, 0, 1.48), (sx * 0.21, 0, 1.48), "Chest", False)
        add_bone(f"UpperArm_{side}", (sx * 0.21, 0, 1.48), (sx * 0.28, -0.02, 1.20), f"Shoulder_{side}", True)
        add_bone(f"LowerArm_{side}", (sx * 0.28, -0.02, 1.20), (sx * 0.30, -0.08, 0.94), f"UpperArm_{side}", True)
        add_bone(f"Hand_{side}", (sx * 0.30, -0.08, 0.94), (sx * 0.31, -0.14, 0.82), f"LowerArm_{side}", True)

    # Legs (grounded at z=0.0)
    for side, sx in (("L", -1.0), ("R", 1.0)):
        add_bone(f"UpperLeg_{side}", (sx * 0.11, 0, 0.94), (sx * 0.12, -0.02, 0.50), "Hips", False)
        add_bone(f"LowerLeg_{side}", (sx * 0.12, -0.02, 0.50), (sx * 0.12, 0.02, 0.08), f"UpperLeg_{side}", True)
        add_bone(f"Foot_{side}", (sx * 0.12, 0.02, 0.08), (sx * 0.12, -0.14, 0.01), f"LowerLeg_{side}", True)

    if with_cape:
        add_bone("Cape_01", (0, 0.17, 1.46), (0, 0.23, 1.05), "Chest", False)
        add_bone("Cape_02", (0, 0.23, 1.05), (0, 0.29, 0.64), "Cape_01", True)
        add_bone("Cape_03", (0, 0.29, 0.64), (0, 0.35, 0.24), "Cape_02", True)

    bpy.ops.object.mode_set(mode="OBJECT")
    return arm_obj


def assign_smooth_bone_weights(mesh_obj, arm_obj, is_cloak=False):
    """Assigns clean analytical vertex weights (never fails on non-manifold sculpted GLBs!)."""
    # Clear existing vertex groups
    mesh_obj.vertex_groups.clear()
    mod = mesh_obj.modifiers.new("Armature", "ARMATURE")
    mod.object = arm_obj
    mesh_obj.parent = arm_obj

    vg = {b.name: mesh_obj.vertex_groups.new(name=b.name) for b in arm_obj.data.bones}

    if is_cloak:
        for v in mesh_obj.data.vertices:
            z = v.co.z
            if z > 1.25:
                w_chest = max(0.0, min(1.0, (z - 1.25) / 0.25))
                vg["Chest"].add([v.index], w_chest, "REPLACE")
                vg["Cape_01"].add([v.index], 1.0 - w_chest, "REPLACE")
            elif z > 0.85:
                t = (1.25 - z) / 0.40
                vg["Cape_01"].add([v.index], 1.0 - t, "REPLACE")
                vg["Cape_02"].add([v.index], t, "REPLACE")
            else:
                t = max(0.0, min(1.0, (0.85 - z) / 0.55))
                vg["Cape_02"].add([v.index], 1.0 - t, "REPLACE")
                vg["Cape_03"].add([v.index], t, "REPLACE")
        return

    # Analytical humanoid body segmentation with smooth joint blending
    mn, mx = get_bounds([mesh_obj])
    H = max(0.1, mx.z - mn.z)
    for v in mesh_obj.data.vertices:
        x, y, z = v.co.x, v.co.y, v.co.z
        nz = (z - mn.z) / H  # 0..1 normalized height
        ax = abs(x)
        side = "R" if x >= 0 else "L"

        if nz >= 0.86:
            vg["Head"].add([v.index], 1.0, "REPLACE")
        elif nz >= 0.81:
            t = (nz - 0.81) / 0.05
            vg["Neck"].add([v.index], 1.0 - t, "REPLACE")
            vg["Head"].add([v.index], t, "REPLACE")
        elif nz >= 0.50:
            # Upper body vs arms/weapons
            if ax > 0.19:
                # Arm + held weapon/shield zone
                if nz > 0.67:
                    vg[f"UpperArm_{side}"].add([v.index], 1.0, "REPLACE")
                elif nz > 0.56:
                    vg[f"LowerArm_{side}"].add([v.index], 1.0, "REPLACE")
                else:
                    vg[f"Hand_{side}"].add([v.index], 1.0, "REPLACE")
            else:
                if nz > 0.69:
                    vg["Chest"].add([v.index], 1.0, "REPLACE")
                elif nz > 0.58:
                    vg["Spine"].add([v.index], 1.0, "REPLACE")
                else:
                    vg["Hips"].add([v.index], 1.0, "REPLACE")
        else:
            # Below waist: differentiate held sword/shield tips (far from centerline) vs legs
            if ax > 0.30 and nz > 0.16:
                vg[f"Hand_{side}"].add([v.index], 1.0, "REPLACE")
            elif nz > 0.27:
                # Upper leg with smooth hip blend
                t = max(0.0, min(1.0, (0.50 - nz) / 0.07))
                vg["Hips"].add([v.index], 1.0 - t, "REPLACE")
                vg[f"UpperLeg_{side}"].add([v.index], t, "REPLACE")
            elif nz > 0.07:
                t = max(0.0, min(1.0, (0.27 - nz) / 0.05))
                vg[f"UpperLeg_{side}"].add([v.index], 1.0 - t, "REPLACE")
                vg[f"LowerLeg_{side}"].add([v.index], t, "REPLACE")
            else:
                vg[f"Foot_{side}"].add([v.index], 1.0, "REPLACE")


def author_skeletal_animations(arm_obj, with_cape=False):
    """Creates full articulated skeletal NLA clips (Idle, Walk, Run, Sprint, Jump, AttackLight, AttackHeavy, Block, Dodge, Hit, Victory, Talk)."""
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="POSE")
    pb = arm_obj.pose.bones
    for b in pb:
        b.rotation_mode = "XYZ"

    if not arm_obj.animation_data:
        arm_obj.animation_data_create()

    def build_clip(name, frame_poses):
        action = bpy.data.actions.new(name=name)
        arm_obj.animation_data.action = action
        for f, bones_dict in frame_poses.items():
            # Reset all bones first
            for b in pb:
                b.location = (0, 0, 0)
                b.rotation_euler = (0, 0, 0)
            for bname, vals in bones_dict.items():
                if bname not in pb:
                    continue
                b = pb[bname]
                if "loc" in vals:
                    b.location = vals["loc"]
                if "rot" in vals:
                    b.rotation_euler = tuple(math.radians(a) for a in vals["rot"])
            for b in pb:
                b.keyframe_insert(data_path="location", frame=f)
                b.keyframe_insert(data_path="rotation_euler", frame=f)
        track = arm_obj.animation_data.nla_tracks.new()
        track.name = name
        track.strips.new(name, start=1, action=action)
        arm_obj.animation_data.action = None

    # 1. Idle (breathing chest, subtle head scan, gentle cape breeze)
    build_clip("Idle", {
        1:  {"Chest": {"rot": (1.5, 0, 0)}, "UpperArm_R": {"rot": (4, 0, -3)}, "UpperArm_L": {"rot": (4, 0, 3)},
             "Cape_01": {"rot": (4, 0, 0)}, "Cape_02": {"rot": (3, 0, -2)}, "Cape_03": {"rot": (4, 0, -3)}},
        24: {"Chest": {"rot": (-1.5, 0, 1.5)}, "Head": {"rot": (0, 0, 4)}, "UpperArm_R": {"rot": (2, 0, -1)},
             "Cape_01": {"rot": (8, 0, 2)}, "Cape_02": {"rot": (7, 0, 3)}, "Cape_03": {"rot": (9, 0, 4)}},
        48: {"Chest": {"rot": (1.5, 0, 0)}, "UpperArm_R": {"rot": (4, 0, -3)}, "UpperArm_L": {"rot": (4, 0, 3)},
             "Cape_01": {"rot": (4, 0, 0)}, "Cape_02": {"rot": (3, 0, -2)}, "Cape_03": {"rot": (4, 0, -3)}},
    })

    # 2. Walk (natural bipedal stride with knee bend, counter-arm swing, hip bob, trailing cape)
    build_clip("Walk", {
        1:  {"Hips": {"loc": (0, 0, -0.02), "rot": (3, 0, -5)}, "Spine": {"rot": (3, 0, 4)},
             "UpperLeg_L": {"rot": (-24, 0, 0)}, "LowerLeg_L": {"rot": (10, 0, 0)}, "Foot_L": {"rot": (8, 0, 0)},
             "UpperLeg_R": {"rot": (22, 0, 0)},  "LowerLeg_R": {"rot": (18, 0, 0)},
             "UpperArm_R": {"rot": (-14, 0, -2)}, "LowerArm_R": {"rot": (-10, 0, 0)},
             "UpperArm_L": {"rot": (14, 0, 2)},   "LowerArm_L": {"rot": (-14, 0, 0)},
             "Cape_01": {"rot": (14, 0, -3)}, "Cape_02": {"rot": (10, 0, -4)}, "Cape_03": {"rot": (8, 0, -5)}},
        12: {"Hips": {"loc": (0, 0, 0.025), "rot": (2, 0, 0)},
             "UpperLeg_L": {"rot": (0, 0, 0)},   "LowerLeg_L": {"rot": (4, 0, 0)},
             "UpperLeg_R": {"rot": (-8, 0, 0)},  "LowerLeg_R": {"rot": (32, 0, 0)},
             "Cape_01": {"rot": (18, 0, 0)}, "Cape_02": {"rot": (14, 0, 1)}, "Cape_03": {"rot": (12, 0, 2)}},
        24: {"Hips": {"loc": (0, 0, -0.02), "rot": (3, 0, 5)}, "Spine": {"rot": (3, 0, -4)},
             "UpperLeg_R": {"rot": (-24, 0, 0)}, "LowerLeg_R": {"rot": (10, 0, 0)}, "Foot_R": {"rot": (8, 0, 0)},
             "UpperLeg_L": {"rot": (22, 0, 0)},  "LowerLeg_L": {"rot": (18, 0, 0)},
             "UpperArm_L": {"rot": (-14, 0, 2)}, "LowerArm_L": {"rot": (-10, 0, 0)},
             "UpperArm_R": {"rot": (14, 0, -2)}, "LowerArm_R": {"rot": (-14, 0, 0)},
             "Cape_01": {"rot": (14, 0, 3)}, "Cape_02": {"rot": (10, 0, 4)}, "Cape_03": {"rot": (8, 0, 5)}},
        36: {"Hips": {"loc": (0, 0, 0.025), "rot": (2, 0, 0)},
             "UpperLeg_R": {"rot": (0, 0, 0)},   "LowerLeg_R": {"rot": (4, 0, 0)},
             "UpperLeg_L": {"rot": (-8, 0, 0)},  "LowerLeg_L": {"rot": (32, 0, 0)},
             "Cape_01": {"rot": (18, 0, 0)}, "Cape_02": {"rot": (14, 0, -1)}, "Cape_03": {"rot": (12, 0, -2)}},
        48: {"Hips": {"loc": (0, 0, -0.02), "rot": (3, 0, -5)}, "Spine": {"rot": (3, 0, 4)},
             "UpperLeg_L": {"rot": (-24, 0, 0)}, "LowerLeg_L": {"rot": (10, 0, 0)}, "Foot_L": {"rot": (8, 0, 0)},
             "UpperLeg_R": {"rot": (22, 0, 0)},  "LowerLeg_R": {"rot": (18, 0, 0)},
             "UpperArm_R": {"rot": (-14, 0, -2)}, "LowerArm_R": {"rot": (-10, 0, 0)},
             "UpperArm_L": {"rot": (14, 0, 2)},   "LowerArm_L": {"rot": (-14, 0, 0)},
             "Cape_01": {"rot": (14, 0, -3)}, "Cape_02": {"rot": (10, 0, -4)}, "Cape_03": {"rot": (8, 0, -5)}},
    })

    # 3. Run / Sprint (forward lean, deep knee drive, billowing crimson cape)
    for cname, lean, stride, cape_ang in (("Run", 11, 36, 28), ("Sprint", 16, 46, 40)):
        build_clip(cname, {
            1:  {"Hips": {"loc": (0, 0, -0.04), "rot": (lean, 0, -8)}, "Spine": {"rot": (5, 0, 6)},
                 "UpperLeg_L": {"rot": (-stride, 0, 0)}, "LowerLeg_L": {"rot": (18, 0, 0)},
                 "UpperLeg_R": {"rot": (stride * 0.85, 0, 0)}, "LowerLeg_R": {"rot": (36, 0, 0)},
                 "UpperArm_R": {"rot": (-26, 0, -5)}, "LowerArm_R": {"rot": (-28, 0, 0)},
                 "UpperArm_L": {"rot": (24, 0, 5)},   "LowerArm_L": {"rot": (-28, 0, 0)},
                 "Cape_01": {"rot": (cape_ang, 0, -5)}, "Cape_02": {"rot": (cape_ang * 0.7, 0, -6)}, "Cape_03": {"rot": (cape_ang * 0.5, 0, -7)}},
            14: {"Hips": {"loc": (0, 0, -0.04), "rot": (lean, 0, 8)}, "Spine": {"rot": (5, 0, -6)},
                 "UpperLeg_R": {"rot": (-stride, 0, 0)}, "LowerLeg_R": {"rot": (18, 0, 0)},
                 "UpperLeg_L": {"rot": (stride * 0.85, 0, 0)}, "LowerLeg_L": {"rot": (36, 0, 0)},
                 "UpperArm_L": {"rot": (-26, 0, 5)},  "LowerArm_L": {"rot": (-28, 0, 0)},
                 "UpperArm_R": {"rot": (24, 0, -5)},  "LowerArm_R": {"rot": (-28, 0, 0)},
                 "Cape_01": {"rot": (cape_ang, 0, 5)}, "Cape_02": {"rot": (cape_ang * 0.7, 0, 6)}, "Cape_03": {"rot": (cape_ang * 0.5, 0, 7)}},
            28: {"Hips": {"loc": (0, 0, -0.04), "rot": (lean, 0, -8)}, "Spine": {"rot": (5, 0, 6)},
                 "UpperLeg_L": {"rot": (-stride, 0, 0)}, "LowerLeg_L": {"rot": (18, 0, 0)},
                 "UpperLeg_R": {"rot": (stride * 0.85, 0, 0)}, "LowerLeg_R": {"rot": (36, 0, 0)},
                 "UpperArm_R": {"rot": (-26, 0, -5)}, "LowerArm_R": {"rot": (-28, 0, 0)},
                 "UpperArm_L": {"rot": (24, 0, 5)},   "LowerArm_L": {"rot": (-28, 0, 0)},
                 "Cape_01": {"rot": (cape_ang, 0, -5)}, "Cape_02": {"rot": (cape_ang * 0.7, 0, -6)}, "Cape_03": {"rot": (cape_ang * 0.5, 0, -7)}},
        })

    # 4. AttackLight (upright heroic sword slash)
    build_clip("AttackLight", {
        1:  {"Spine": {"rot": (0, 0, -14)}, "Chest": {"rot": (-3, 0, -12)},
             "UpperArm_R": {"rot": (-54, -14, -18)}, "LowerArm_R": {"rot": (-28, 0, 0)},
             "UpperArm_L": {"rot": (-14, 0, 12)}, "Cape_01": {"rot": (-8, 0, -10)}},
        9:  {"Hips": {"loc": (0, -0.06, -0.02), "rot": (-4, 0, 10)}, "Spine": {"rot": (-3, 0, 12)}, "Chest": {"rot": (-3, 0, 14)},
             "UpperArm_R": {"rot": (28, 16, 22)}, "LowerArm_R": {"rot": (-10, 0, 0)}, "Hand_R": {"rot": (12, 0, 0)},
             "UpperArm_L": {"rot": (12, 0, -10)}, "UpperLeg_L": {"rot": (14, 0, 0)},
             "Cape_01": {"rot": (-18, 0, 14)}, "Cape_02": {"rot": (-14, 0, 16)}},
        20: {"Spine": {"rot": (0, 0, 0)}, "UpperArm_R": {"rot": (4, 0, -3)}, "Cape_01": {"rot": (-4, 0, 0)}},
    })

    # 5. AttackHeavy (upright two-stage overhead cleave)
    build_clip("AttackHeavy", {
        1:  {"Hips": {"loc": (0, 0.04, 0)}, "Spine": {"rot": (6, 0, -18)}, "Chest": {"rot": (6, 0, -16)},
             "UpperArm_R": {"rot": (-92, -12, -14)}, "LowerArm_R": {"rot": (-22, 0, 0)},
             "Cape_01": {"rot": (-12, 0, -14)}},
        12: {"Hips": {"loc": (0, -0.10, -0.04), "rot": (-6, 0, 14)}, "Spine": {"rot": (-5, 0, 16)}, "Chest": {"rot": (-4, 0, 16)},
             "UpperArm_R": {"rot": (38, 18, 26)}, "LowerArm_R": {"rot": (-8, 0, 0)},
             "UpperLeg_L": {"rot": (18, 0, 0)}, "LowerLeg_L": {"rot": (-18, 0, 0)},
             "Cape_01": {"rot": (-24, 0, 18)}, "Cape_02": {"rot": (-20, 0, 20)}},
        26: {"Spine": {"rot": (0, 0, 0)}, "UpperArm_R": {"rot": (4, 0, -3)}, "Cape_01": {"rot": (-4, 0, 0)}},
    })

    # 6. Block (raised kite shield brace)
    build_clip("Block", {
        1:  {"Hips": {"loc": (0, -0.04, -0.05), "rot": (6, 0, 12)}, "Chest": {"rot": (4, 0, 10)},
             "UpperArm_L": {"rot": (-42, 22, -16)}, "LowerArm_L": {"rot": (-52, 0, 24)},
             "UpperArm_R": {"rot": (12, 0, -14)}, "Cape_01": {"rot": (10, 0, 8)}},
        16: {"Hips": {"loc": (0, -0.04, -0.05), "rot": (6, 0, 12)}, "Chest": {"rot": (4, 0, 10)},
             "UpperArm_L": {"rot": (-42, 22, -16)}, "LowerArm_L": {"rot": (-52, 0, 24)},
             "UpperArm_R": {"rot": (12, 0, -14)}, "Cape_01": {"rot": (12, 0, 10)}},
    })

    # 7. Jump, Dodge, Hit, Victory, Talk
    build_clip("Jump", {
        1:  {"Hips": {"loc": (0, 0, 0.18)}, "UpperLeg_L": {"rot": (-28, 0, 0)}, "LowerLeg_L": {"rot": (44, 0, 0)},
             "UpperLeg_R": {"rot": (-18, 0, 0)}, "LowerLeg_R": {"rot": (34, 0, 0)},
             "Cape_01": {"rot": (32, 0, 0)}, "Cape_02": {"rot": (26, 0, 0)}},
        16: {"Hips": {"loc": (0, 0, 0)}, "Cape_01": {"rot": (8, 0, 0)}},
    })
    build_clip("Dodge", {
        1:  {"Hips": {"loc": (0, 0, -0.14), "rot": (24, 0, 0)}, "Spine": {"rot": (18, 0, 0)},
             "Cape_01": {"rot": (44, 0, 0)}, "Cape_02": {"rot": (34, 0, 0)}},
        16: {"Hips": {"loc": (0, 0, 0), "rot": (0, 0, 0)}, "Cape_01": {"rot": (8, 0, 0)}},
    })
    build_clip("Hit", {
        1:  {"Spine": {"rot": (-14, 0, -8)}, "Head": {"rot": (-14, 0, 0)}, "Cape_01": {"rot": (-10, 0, 0)}},
        12: {"Spine": {"rot": (0, 0, 0)}, "Cape_01": {"rot": (6, 0, 0)}},
    })
    build_clip("Victory", {
        1:  {"Chest": {"rot": (-8, 0, 0)}, "UpperArm_R": {"rot": (-128, 0, -16)}, "Cape_01": {"rot": (14, 0, 0)}},
        24: {"Chest": {"rot": (-6, 0, 4)}, "UpperArm_R": {"rot": (-122, 0, -12)}, "Cape_01": {"rot": (18, 0, 4)}},
    })
    build_clip("Talk", {
        1:  {"Chest": {"rot": (2, 0, -4)}, "Head": {"rot": (2, 0, -5)}, "UpperArm_R": {"rot": (-22, 0, -8)}, "LowerArm_R": {"rot": (-30, 0, 0)}},
        18: {"Chest": {"rot": (3, 0, 5)},  "Head": {"rot": (-2, 0, 6)}, "UpperArm_R": {"rot": (-32, 0, -12)}, "LowerArm_R": {"rot": (-42, 0, 0)}},
        36: {"Chest": {"rot": (2, 0, -4)}, "Head": {"rot": (2, 0, -5)}, "UpperArm_R": {"rot": (-22, 0, -8)}, "LowerArm_R": {"rot": (-30, 0, 0)}},
    })
    bpy.ops.object.mode_set(mode="OBJECT")


def build_rigged_character(src_glb, dst_glb, target_height, rot_z_deg=180.0,
                           strip_pedestal_z=None, is_hero_warrior=False):
    clear_scene()
    bpy.ops.import_scene.gltf(filepath=src_glb)
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for m in meshes:
        m.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    body = bpy.context.active_object
    body.name = os.path.splitext(os.path.basename(dst_glb))[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    if strip_pedestal_z is not None:
        mn0, mx0 = get_bounds([body])
        z_cut = mn0.z + (mx0.z - mn0.z) * strip_pedestal_z
        bm = bmesh.new()
        bm.from_mesh(body.data)
        del_v = [v for v in bm.verts if v.co.z < z_cut]
        if del_v:
            bmesh.ops.delete(bm, geom=del_v, context="VERTS")
        bm.to_mesh(body.data)
        bm.free()

    mn, mx = get_bounds([body])
    dims = mx - mn
    scale = target_height / max(0.001, dims.z)
    body.scale = (scale, scale, scale)
    bpy.ops.object.transform_apply(scale=True)
    if rot_z_deg != 0.0:
        body.rotation_euler = Euler((0, 0, math.radians(rot_z_deg)), "XYZ")
        bpy.ops.object.transform_apply(rotation=True)

    mn, mx = get_bounds([body])
    center_xy = (mn + mx) * 0.5
    body.location = Vector((-center_xy.x, -center_xy.y, -mn.z))
    bpy.ops.object.transform_apply(location=True)

    arm = build_humanoid_armature(body.name, height=target_height, with_cape=is_hero_warrior)

    if is_hero_warrior:
        darken_knight_armor_materials(body)
        emblem_path = os.path.join(TEX_DIR, "ordem_crimson_cloak_emblem.png")
        create_crimson_emblem_texture(emblem_path)
        cloak = create_sculpted_crimson_cloak(emblem_path)
        assign_smooth_bone_weights(cloak, arm, is_cloak=True)

    assign_smooth_bone_weights(body, arm, is_cloak=False)
    author_skeletal_animations(arm, with_cape=is_hero_warrior)

    bpy.ops.export_scene.gltf(
        filepath=dst_glb,
        export_format="GLB",
        export_yup=True,
        export_normals=True,
        export_texcoords=True,
        export_materials="EXPORT",
        export_skins=True,
        export_animations=True,
        export_nla_strips=True,
    )
    print(f"RIGGED v4.1: {os.path.relpath(dst_glb, ROOT)} | {os.path.getsize(dst_glb)//1024} KB")


if __name__ == "__main__":
    build_rigged_character(
        os.path.join(HERO_DIR, "warrior_knight.glb"),
        os.path.join(CHARS_DIR, "guerreiro_ordem.glb"),
        target_height=1.86, rot_z_deg=180.0, is_hero_warrior=True,
    )
    build_rigged_character(
        os.path.join(HERO_DIR, "enemy_knight.glb"),
        os.path.join(CHARS_DIR, "sentinela_inimigo.glb"),
        target_height=1.90, rot_z_deg=180.0, strip_pedestal_z=0.020, is_hero_warrior=False,
    )
    build_rigged_character(
        os.path.join(HERO_DIR, "npc_innkeeper.glb"),
        os.path.join(CHARS_DIR, "mestre_aldric.glb"),
        target_height=1.78, rot_z_deg=0.0, is_hero_warrior=False,
    )
    print("ALL V4.1 RIGGED CHARACTERS EXPORTED.")
