"""
v3.0 Professional Anatomical Character Pipeline (Blender 4.0):
Upgrades the MIT-licensed 67-bone Mixamo anatomical humanoid (base_xbot_mit.glb)
into 3 distinct medieval characters with sculpted plate armor, flowing cloak,
hair/beard, PBR materials, real motion-capture Idle/Walk/Run/Interact/Defeat clips,
and retargeted combat animations.

Generates:
  - assets/characters/guerreiro_ordem.glb
  - assets/characters/sentinela_inimigo.glb
  - assets/characters/mestre_aldric.glb
"""
import bpy
import bmesh
import math
import os
from mathutils import Vector, Matrix, Euler

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BASE_GLB = os.path.join(ROOT, "assets", "characters", "base_xbot_mit.glb")
OUT_CHARS = os.path.join(ROOT, "assets", "characters")


def make_mat(name, color, roughness=0.5, metallic=0.0, emission=None, emission_strength=0.0):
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


def add_armor_piece(arm_obj, bone_name, name, shape, scale_cm, offset_cm, rot_deg, mat, bevel_cm=1.0):
    """
    Creates a sculpted armor/clothing piece positioned directly at the given Mixamo bone
    in Armature local space (centimeters, matching Xbot's 0.01 Armature scale) and skins it via vertex group.
    """
    bone = arm_obj.data.bones.get(bone_name)
    if not bone:
        return None
    bm = bmesh.new()
    if shape == "box":
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=scale_cm, verts=bm.verts)
        if bevel_cm > 0:
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel_cm, segments=2, affect='EDGES', clamp_overlap=True)
    elif shape == "sphere":
        bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=12, radius=1.0)
        bmesh.ops.scale(bm, vec=scale_cm, verts=bm.verts)
    elif shape == "pauldron":
        bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=12, radius=1.0)
        for v in bm.verts:
            if v.co.z < -0.2:
                v.co.z = -0.2
        bmesh.ops.scale(bm, vec=scale_cm, verts=bm.verts)

    # Generate UV1
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        f.smooth = True
        for l in f.loops:
            l[uv].uv = (l.vert.co.x * 0.02 + 0.5, l.vert.co.z * 0.02 + 0.5)

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)

    # Position at bone head in Armature local space
    center = bone.head_local + Vector(offset_cm)
    obj.location = center
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)

    vg = obj.vertex_groups.new(name=bone_name)
    vg.add([v.index for v in obj.data.vertices], 1.0, 'REPLACE')
    obj.parent = arm_obj
    mod = obj.modifiers.new(name="Armature", type='ARMATURE')
    mod.object = arm_obj
    return obj


def add_combat_action(arm_obj, name, keyframes):
    """Adds a clean skeletal animation clip on top of the Mixamo 67-bone armature."""
    action = bpy.data.actions.new(name=name)
    action.use_fake_user = True
    arm_obj.animation_data_create()
    arm_obj.animation_data.action = action
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='POSE')

    for pb in arm_obj.pose.bones:
        pb.rotation_mode = 'XYZ'

    for frame, pose in sorted(keyframes.items()):
        for pb in arm_obj.pose.bones:
            pb.rotation_euler = (0.0, 0.0, 0.0)
        for bname, degs in pose.items():
            pb = arm_obj.pose.bones.get(bname)
            if pb:
                pb.rotation_euler = tuple(math.radians(a) for a in degs)
                pb.keyframe_insert(data_path="rotation_euler", frame=frame)
        # Key core spine/arms so clips don't bleed
        for core in [
            "mixamorig:Hips", "mixamorig:Spine1", "mixamorig:Spine2", "mixamorig:Head",
            "mixamorig:RightArm", "mixamorig:RightForeArm", "mixamorig:LeftArm", "mixamorig:LeftForeArm",
            "mixamorig:LeftUpLeg", "mixamorig:LeftLeg", "mixamorig:RightUpLeg", "mixamorig:RightLeg",
        ]:
            pb = arm_obj.pose.bones.get(core)
            if pb:
                pb.keyframe_insert(data_path="rotation_euler", frame=frame)

    bpy.ops.object.mode_set(mode='OBJECT')
    track = arm_obj.animation_data.nla_tracks.new()
    track.name = name
    strip = track.strips.new(name, int(min(keyframes.keys())), action)
    strip.name = name


def build_v3_character(filename: str, role: str):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=BASE_GLB)

    arm_obj = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]

    # 1. Restyle base humanoid body & joints PBR materials for medieval realism
    for mat in bpy.data.materials:
        if not mat.use_nodes:
            continue
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if not bsdf:
            continue
        if "HighLimbs" in mat.name or "Surface" in mat.name:
            if role == "warrior":
                mat.name = "MAT_ArmorSteel"
                bsdf.inputs["Base Color"].default_value = (0.22, 0.24, 0.28, 1.0)
                bsdf.inputs["Metallic"].default_value = 0.85
                bsdf.inputs["Roughness"].default_value = 0.36
            elif role == "enemy":
                mat.name = "MAT_EnemyArmor"
                bsdf.inputs["Base Color"].default_value = (0.12, 0.11, 0.13, 1.0)
                bsdf.inputs["Metallic"].default_value = 0.88
                bsdf.inputs["Roughness"].default_value = 0.42
            else:  # Mestre Aldric
                mat.name = "MAT_AldricTunic"
                bsdf.inputs["Base Color"].default_value = (0.36, 0.25, 0.17, 1.0)
                bsdf.inputs["Metallic"].default_value = 0.02
                bsdf.inputs["Roughness"].default_value = 0.88
        else:
            # Under-layer gambeson / leather / linen
            if role == "warrior":
                bsdf.inputs["Base Color"].default_value = (0.14, 0.11, 0.09, 1.0)
                bsdf.inputs["Metallic"].default_value = 0.12
                bsdf.inputs["Roughness"].default_value = 0.78
            elif role == "enemy":
                bsdf.inputs["Base Color"].default_value = (0.32, 0.07, 0.08, 1.0)
                bsdf.inputs["Metallic"].default_value = 0.15
                bsdf.inputs["Roughness"].default_value = 0.75
            else:
                bsdf.inputs["Base Color"].default_value = (0.68, 0.56, 0.44, 1.0)
                bsdf.inputs["Metallic"].default_value = 0.0
                bsdf.inputs["Roughness"].default_value = 0.76

    # 2. Add sculpted medieval armor, crimson/navy cloak, belt, hair/beard/helm on real Mixamo bones
    m_steel = make_mat("MAT_ArmorSteel", (0.24, 0.26, 0.30), roughness=0.34, metallic=0.88)
    m_bronze = make_mat("MAT_ArmorBronze", (0.64, 0.50, 0.24), roughness=0.35, metallic=0.85)
    m_leather = make_mat("MAT_ArmorLeather", (0.22, 0.13, 0.08), roughness=0.72, metallic=0.05)
    m_cloak = make_mat(
        "MAT_HeroCloak" if role == "warrior" else "MAT_EnemyCloak",
        (0.38, 0.09, 0.11) if role == "warrior" else (0.22, 0.05, 0.06),
        roughness=0.86,
    )
    m_gold = make_mat("MAT_OrderGold", (0.85, 0.68, 0.28), roughness=0.30, metallic=0.82, emission=(0.85, 0.68, 0.28), emission_strength=0.45)
    m_teal = make_mat("MAT_SmartTeal", (0.024, 0.698, 0.698), roughness=0.25, metallic=0.40, emission=(0.024, 0.698, 0.698), emission_strength=1.2)
    m_hair = make_mat("MAT_HairV3", (0.14, 0.09, 0.06) if role == "warrior" else (0.68, 0.66, 0.64), roughness=0.80)

    if role in ("warrior", "enemy"):
        # Sculpted Gothic Pauldrons on real shoulders
        add_armor_piece(arm_obj, "mixamorig:LeftArm", "Pauldron_L", "pauldron", (12, 13, 10), (3, 0, 5), (0, -15, 0), m_steel)
        add_armor_piece(arm_obj, "mixamorig:RightArm", "Pauldron_R", "pauldron", (12, 13, 10), (-3, 0, 5), (0, 15, 0), m_steel)
        # Breastplate Cuirass & Gorget
        add_armor_piece(arm_obj, "mixamorig:Spine2", "CuirassPlate", "box", (34, 24, 30), (0, 1, 8), (0, 0, 0), m_steel, bevel_cm=3.5)
        add_armor_piece(arm_obj, "mixamorig:Spine2", "GorgetCollar", "sphere", (13, 13, 6), (0, 0, 24), (0, 0, 0), m_bronze)
        # Leather Belt + Pouches + Armored Tassets
        add_armor_piece(arm_obj, "mixamorig:Hips", "WarriorBelt", "box", (36, 25, 8), (0, 0, 2), (0, 0, 0), m_leather, bevel_cm=1.2)
        add_armor_piece(arm_obj, "mixamorig:Hips", "BeltBuckle", "box", (8, 5, 8), (0, -13, 2), (0, 0, 0), m_bronze, bevel_cm=0.8)
        # Flowing Pleated Cloak draped behind shoulders (matching referencia_oficial_usuario.jpg!)
        add_armor_piece(arm_obj, "mixamorig:Spine2", "HeroCloakUpper", "box", (44, 5, 48), (0, 15, -6), (8, 0, 0), m_cloak, bevel_cm=1.2)
        add_armor_piece(arm_obj, "mixamorig:Hips", "HeroCloakLower", "box", (54, 4, 62), (0, 19, -30), (6, 0, 0), m_cloak, bevel_cm=1.0)
        if role == "warrior":
            # Gold Scales-of-Justice emblem on back of cloak + hair/beard
            add_armor_piece(arm_obj, "mixamorig:Spine2", "CloakCrestStem", "box", (2.2, 2.0, 16), (0, 18.2, -2), (8, 0, 0), m_gold, bevel_cm=0.3)
            add_armor_piece(arm_obj, "mixamorig:Spine2", "CloakCrestBar", "box", (14, 2.0, 2.0), (0, 18.2, 4), (8, 0, 0), m_gold, bevel_cm=0.3)
            add_armor_piece(arm_obj, "mixamorig:Spine2", "CloakTrimTeal", "box", (55, 4.4, 3.5), (0, 22, -60), (6, 0, 0), m_teal, bevel_cm=0.4)
            add_armor_piece(arm_obj, "mixamorig:Head", "WarriorHair", "sphere", (11.5, 12.2, 8.5), (0, 1.5, 13), (0, 0, 0), m_hair)
            add_armor_piece(arm_obj, "mixamorig:Head", "WarriorBeard", "box", (10, 7, 7), (0, -7, 1.5), (0, 0, 0), m_hair, bevel_cm=2.0)
        else:
            # Enemy full knight helm crest + glowing visor
            add_armor_piece(arm_obj, "mixamorig:Head", "EnemyCrest", "box", (4, 22, 8), (0, 2, 21), (0, 0, 0), m_cloak, bevel_cm=0.8)
            m_visor = make_mat("MAT_EnemyVisor", (0.95, 0.20, 0.08), roughness=0.2, emission=(0.95, 0.20, 0.08), emission_strength=2.4)
            add_armor_piece(arm_obj, "mixamorig:Head", "EnemyVisor", "box", (14, 4, 2.5), (0, -10.5, 10), (0, 0, 0), m_visor, bevel_cm=0.3)
    else:
        # Mestre Aldric: leather tavern vest, scholar apron, silver hair & beard
        add_armor_piece(arm_obj, "mixamorig:Spine2", "AldricVest", "box", (33, 23, 30), (0, 0, 7), (0, 0, 0), m_leather, bevel_cm=3.0)
        add_armor_piece(arm_obj, "mixamorig:Spine2", "AldricEmblem", "box", (7, 3, 7), (0, -12.5, 12), (0, 0, 0), m_teal, bevel_cm=0.4)
        add_armor_piece(arm_obj, "mixamorig:Head", "AldricHair", "sphere", (11.2, 12.0, 8.2), (0, 1.2, 13), (0, 0, 0), m_hair)
        add_armor_piece(arm_obj, "mixamorig:Head", "AldricBeard", "box", (11, 8, 9), (0, -7, 0), (0, 0, 0), m_hair, bevel_cm=2.2)

    # 3. Rename real Mixamo motion-capture animations to match PlayerController/EnemyAI state names
    rename_map = {
        "idle_Armature": "Idle",
        "walk_Armature": "Walk",
        "run_Armature": "Run",
        "agree_Armature": "Interact" if role != "aldric" else "Talk",
        "sad_pose_Armature": "Defeat",
        "sneak_pose_Armature": "Dodge",
    }
    if arm_obj.animation_data:
        for tr in arm_obj.animation_data.nla_tracks:
            for st in tr.strips:
                if st.action and st.action.name in rename_map:
                    new_name = rename_map[st.action.name]
                    st.action.name = new_name
                    tr.name = new_name
                    st.name = new_name
    for a in list(bpy.data.actions):
        if a.name in rename_map:
            a.name = rename_map[a.name]

    # Duplicate Run as Sprint so Sprint uses real mocap stride
    run_act = bpy.data.actions.get("Run")
    if run_act and role != "aldric":
        sprint_act = run_act.copy()
        sprint_act.name = "Sprint"
        tr = arm_obj.animation_data.nla_tracks.new()
        tr.name = "Sprint"
        tr.strips.new("Sprint", 1, sprint_act)

    # 4. Add crisp combat animations on the real Mixamo 67-bone rig
    if role != "aldric":
        add_combat_action(arm_obj, "AttackLight", {
            1:  {"mixamorig:Spine2": (5, -25, 0), "mixamorig:RightArm": (-55, 25, -45), "mixamorig:RightForeArm": (0, 0, 35)},
            8:  {"mixamorig:Spine2": (12, 35, 0), "mixamorig:RightArm": (25, -55, 35),  "mixamorig:RightForeArm": (0, 0, 15)},
            16: {"mixamorig:Spine2": (0, 0, 0),   "mixamorig:RightArm": (0, 0, 0)},
        })
        add_combat_action(arm_obj, "AttackHeavy", {
            1:  {"mixamorig:Spine2": (-10, -20, 0), "mixamorig:RightArm": (-110, 15, -20), "mixamorig:RightForeArm": (0, 0, 30)},
            12: {"mixamorig:Spine2": (22, 28, 0),   "mixamorig:RightArm": (45, -35, 25),   "mixamorig:RightForeArm": (0, 0, 10)},
            24: {"mixamorig:Spine2": (0, 0, 0),     "mixamorig:RightArm": (0, 0, 0)},
        })
        add_combat_action(arm_obj, "Block", {
            1:  {"mixamorig:Spine2": (6, 20, 0), "mixamorig:LeftArm": (-45, -35, 25), "mixamorig:LeftForeArm": (0, 0, -55)},
            20: {"mixamorig:Spine2": (6, 20, 0), "mixamorig:LeftArm": (-45, -35, 25), "mixamorig:LeftForeArm": (0, 0, -55)},
        })
        add_combat_action(arm_obj, "Jump", {
            1:  {"mixamorig:Spine2": (10, 0, 0), "mixamorig:LeftUpLeg": (-25, 0, 0), "mixamorig:LeftLeg": (40, 0, 0), "mixamorig:RightUpLeg": (-25, 0, 0), "mixamorig:RightLeg": (40, 0, 0)},
            12: {"mixamorig:Spine2": (-4, 0, 0), "mixamorig:LeftUpLeg": (-35, 0, 0), "mixamorig:RightUpLeg": (15, 0, 0)},
            22: {"mixamorig:Spine2": (0, 0, 0)},
        })
        add_combat_action(arm_obj, "Hit", {
            1:  {"mixamorig:Spine2": (-18, -14, 0), "mixamorig:Head": (-14, 0, 0)},
            12: {"mixamorig:Spine2": (0, 0, 0),     "mixamorig:Head": (0, 0, 0)},
        })
        add_combat_action(arm_obj, "Victory", {
            1:  {"mixamorig:Spine2": (-6, 0, 0), "mixamorig:RightArm": (-135, 0, -15)},
            28: {"mixamorig:Spine2": (-8, 0, 0), "mixamorig:RightArm": (-142, 0, -18)},
        })

    out_path = os.path.join(OUT_CHARS, filename)
    bpy.ops.export_scene.gltf(
        filepath=out_path,
        export_format='GLB',
        export_yup=True,
        export_normals=True,
        export_materials='EXPORT',
        export_animations=True,
        export_nla_strips=True,
        export_skins=True,
        export_apply=False,
    )
    print(f"V3 ANATOMICAL CHARACTER: {filename} -> {os.path.getsize(out_path)//1024} KB")


if __name__ == "__main__":
    build_v3_character("guerreiro_ordem.glb", "warrior")
    build_v3_character("sentinela_inimigo.glb", "enemy")
    build_v3_character("mestre_aldric.glb", "aldric")
    print("ALL V3 ANATOMICAL CHARACTERS EXPORTED.")
