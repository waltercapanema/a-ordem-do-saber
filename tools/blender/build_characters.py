"""
Blender 4.0 headless script to generate articulated, skeletal-rigged medieval characters
with multi-piece plate armor, cloak, facial features, bone sockets (Hand_R, Hand_L),
and baked keyframe skeletal animations exported to GLB.

Generates:
  - assets/characters/guerreiro_ordem.glb (13 animations)
  - assets/characters/sentinela_inimigo.glb (7 animations)
  - assets/characters/mestre_aldric.glb (2 animations)
"""
import bpy
import bmesh
import math
import os
from mathutils import Vector, Matrix, Euler

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT_CHARS = os.path.join(ROOT, "assets", "characters")
os.makedirs(OUT_CHARS, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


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


def create_sculpted_part(name, shape, scale, loc, rot=(0, 0, 0), mat=None, bevel=0.012, subdiv=1):
    """Creates a smooth, beveled, organically shaped armor/body part bound to a bone."""
    bm = bmesh.new()
    if shape == "box":
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=scale, verts=bm.verts)
        if bevel > 0:
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect='EDGES', clamp_overlap=True)
    elif shape == "limb":
        bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=14,
            radius1=scale[0], radius2=scale[1], depth=scale[2]
        )
    elif shape == "head":
        bmesh.ops.create_uvsphere(bm, u_segments=18, v_segments=14, radius=1.0)
        bmesh.ops.scale(bm, vec=scale, verts=bm.verts)
    elif shape == "pauldron":
        bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=10, radius=1.0)
        for v in bm.verts:
            if v.co.z < -0.25:
                v.co.z = -0.25
        bmesh.ops.scale(bm, vec=scale, verts=bm.verts)

    for f in bm.faces:
        f.smooth = True

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    if mat:
        mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    bpy.context.collection.objects.link(obj)
    if subdiv > 0:
        mod = obj.modifiers.new(name="Subsurf", type='SUBSURF')
        mod.levels = subdiv
        mod.render_levels = subdiv
    return obj


def build_armature():
    arm_data = bpy.data.armatures.new("CharacterRig")
    arm_obj = bpy.data.objects.new("CharacterRig", arm_data)
    bpy.context.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='EDIT')

    bones_spec = [
        # (name, head, tail, parent)
        ("Hips",          (0, 0, 0.96),     (0, 0, 1.12),     None),
        ("Spine",         (0, 0, 1.12),     (0, 0, 1.38),     "Hips"),
        ("Chest",         (0, 0, 1.38),     (0, 0, 1.56),     "Spine"),
        ("Neck",          (0, 0, 1.56),     (0, 0, 1.65),     "Chest"),
        ("Head",          (0, 0, 1.65),     (0, 0, 1.88),     "Neck"),
        ("Cloak_Upper",   (0, -0.14, 1.48), (0, -0.20, 1.02), "Chest"),
        ("Cloak_Lower",   (0, -0.20, 1.02), (0, -0.26, 0.42), "Cloak_Upper"),

        ("UpperArm_L",    (-0.22, 0, 1.48), (-0.30, 0, 1.20), "Chest"),
        ("LowerArm_L",    (-0.30, 0, 1.20), (-0.34, 0.04, 0.94), "UpperArm_L"),
        ("Hand_L",        (-0.34, 0.04, 0.94), (-0.36, 0.08, 0.84), "LowerArm_L"),

        ("UpperArm_R",    (0.22, 0, 1.48),  (0.30, 0, 1.20),  "Chest"),
        ("LowerArm_R",    (0.30, 0, 1.20),  (0.34, 0.04, 0.94), "UpperArm_R"),
        ("Hand_R",        (0.34, 0.04, 0.94), (0.36, 0.08, 0.84), "LowerArm_R"),

        ("Thigh_L",       (-0.11, 0, 0.94), (-0.12, 0, 0.50), "Hips"),
        ("Shin_L",        (-0.12, 0, 0.50), (-0.12, -0.02, 0.08), "Thigh_L"),
        ("Foot_L",        (-0.12, -0.02, 0.08), (-0.12, 0.14, 0.02), "Shin_L"),

        ("Thigh_R",       (0.11, 0, 0.94),  (0.12, 0, 0.50),  "Hips"),
        ("Shin_R",        (0.12, 0, 0.50),  (0.12, -0.02, 0.08), "Thigh_R"),
        ("Foot_R",        (0.12, -0.02, 0.08), (0.12, 0.14, 0.02), "Shin_R"),
    ]

    eb = arm_data.edit_bones
    for name, head, tail, parent in bones_spec:
        b = eb.new(name)
        b.head = Vector(head)
        b.tail = Vector(tail)
        if parent:
            b.parent = eb[parent]

    bpy.ops.object.mode_set(mode='OBJECT')
    return arm_obj


def attach_to_bone(obj, arm_obj, bone_name):
    """Binds mesh cleanly to bone via Armature modifier + Vertex Group (standard glTF SkinnedMesh)."""
    vg = obj.vertex_groups.new(name=bone_name)
    vg.add([v.index for v in obj.data.vertices], 1.0, 'REPLACE')
    obj.parent = arm_obj
    mod = obj.modifiers.new(name="Armature", type='ARMATURE')
    mod.object = arm_obj


def populate_character_geometry(arm_obj, role="warrior"):
    if role == "warrior":
        m_steel = make_mat("MAT_ArmorSteel", (0.28, 0.30, 0.33), roughness=0.36, metallic=0.88)
        m_bronze = make_mat("MAT_ArmorTrim", (0.58, 0.45, 0.24), roughness=0.38, metallic=0.84)
        m_gambeson = make_mat("MAT_Gambeson", (0.12, 0.15, 0.21), roughness=0.86)
        m_leather = make_mat("MAT_Leather", (0.22, 0.13, 0.08), roughness=0.72)
        m_cloak = make_mat("MAT_CloakNavy", (0.05, 0.09, 0.16), roughness=0.88)
        m_skin = make_mat("MAT_Skin", (0.72, 0.53, 0.42), roughness=0.62)
        m_hair = make_mat("MAT_Hair", (0.16, 0.11, 0.08), roughness=0.78)
        m_teal = make_mat("MAT_SmartTeal", (0.024, 0.698, 0.698), roughness=0.25, metallic=0.4, emission=(0.024, 0.698, 0.698), emission_strength=1.2)
    elif role == "enemy":
        m_steel = make_mat("MAT_EnemySteel", (0.15, 0.14, 0.16), roughness=0.44, metallic=0.85)
        m_bronze = make_mat("MAT_EnemyCrimson", (0.48, 0.10, 0.10), roughness=0.48, metallic=0.35)
        m_gambeson = make_mat("MAT_EnemyCloth", (0.10, 0.08, 0.09), roughness=0.90)
        m_leather = make_mat("MAT_Leather", (0.16, 0.10, 0.07), roughness=0.75)
        m_cloak = make_mat("MAT_EnemyCloak", (0.26, 0.06, 0.07), roughness=0.88)
        m_skin = make_mat("MAT_VisorGlow", (0.85, 0.22, 0.10), roughness=0.2, emission=(0.95, 0.20, 0.08), emission_strength=2.2)
        m_hair = m_steel
        m_teal = m_bronze
    else:  # Mestre Aldric (tavern keeper / scholar)
        m_steel = make_mat("MAT_AldricTunic", (0.22, 0.14, 0.10), roughness=0.88)
        m_bronze = make_mat("MAT_AldricVest", (0.09, 0.16, 0.24), roughness=0.82)
        m_gambeson = make_mat("MAT_AldricApron", (0.42, 0.36, 0.28), roughness=0.90)
        m_leather = make_mat("MAT_Leather", (0.20, 0.12, 0.07), roughness=0.72)
        m_cloak = make_mat("MAT_AldricShawl", (0.12, 0.18, 0.26), roughness=0.86)
        m_skin = make_mat("MAT_Skin", (0.74, 0.56, 0.45), roughness=0.64)
        m_hair = make_mat("MAT_AldricBeard", (0.68, 0.66, 0.64), roughness=0.82)
        m_teal = make_mat("MAT_SmartTeal", (0.024, 0.698, 0.698), roughness=0.30, metallic=0.3, emission=(0.024, 0.698, 0.698), emission_strength=0.9)

    parts = []
    def add(name, shape, scale, loc, bone, mat, rot=(0, 0, 0), bevel=0.015, subdiv=1):
        o = create_sculpted_part(name, shape, scale, loc, rot=rot, mat=mat, bevel=bevel, subdiv=subdiv)
        attach_to_bone(o, arm_obj, bone)
        parts.append(o)

    # Torso / Cuirass / Belt / Tassets
    add("Pelvis", "box", (0.31, 0.20, 0.20), (0, 0, 1.00), "Hips", m_gambeson, bevel=0.03)
    add("Belt", "box", (0.35, 0.23, 0.07), (0, 0, 1.05), "Hips", m_leather, bevel=0.012)
    add("BeltBuckle", "box", (0.07, 0.04, 0.07), (0, 0.12, 1.05), "Hips", m_bronze, bevel=0.008)
    add("BeltPouch_L", "box", (0.08, 0.07, 0.10), (-0.18, 0.05, 1.00), "Hips", m_leather, bevel=0.012)
    add("BeltPouch_R", "box", (0.08, 0.07, 0.10), (0.18, 0.05, 1.00), "Hips", m_leather, bevel=0.012)
    add("Tasset_L", "box", (0.14, 0.04, 0.24), (-0.11, 0.10, 0.88), "Hips", m_steel, bevel=0.01)
    add("Tasset_R", "box", (0.14, 0.04, 0.24), (0.11, 0.10, 0.88), "Hips", m_steel, bevel=0.01)

    add("Abdomen", "box", (0.30, 0.21, 0.26), (0, 0, 1.24), "Spine", m_gambeson, bevel=0.035)
    add("Cuirass", "box", (0.40, 0.26, 0.32), (0, 0.01, 1.44), "Chest", m_steel, bevel=0.045)
    add("ChestEmblem", "box", (0.12, 0.04, 0.12), (0, 0.14, 1.45), "Chest", m_teal, bevel=0.006, subdiv=0)
    add("Gorget", "limb", (0.11, 0.13, 0.10), (0, 0, 1.59), "Neck", m_bronze, subdiv=1)

    # Head & Facial features (or full helmet for enemy)
    if role == "enemy":
        add("Helmet", "head", (0.125, 0.14, 0.155), (0, 0.01, 1.76), "Head", m_steel, subdiv=1)
        add("HelmetCrest", "box", (0.035, 0.22, 0.08), (0, -0.02, 1.91), "Head", m_bronze, bevel=0.008)
        add("VisorSlit", "box", (0.15, 0.05, 0.028), (0, 0.12, 1.76), "Head", m_skin, bevel=0.004, subdiv=0)
    else:
        add("HeadBase", "head", (0.105, 0.115, 0.132), (0, 0.01, 1.76), "Head", m_skin, subdiv=1)
        add("Nose", "box", (0.024, 0.036, 0.044), (0, 0.12, 1.76), "Head", m_skin, bevel=0.006, subdiv=1)
        add("HairCrown", "head", (0.112, 0.122, 0.085), (0, -0.01, 1.83), "Head", m_hair, subdiv=1)
        add("Beard", "box", (0.11, 0.09, 0.09), (0, 0.06, 1.67), "Head", m_hair, bevel=0.022, subdiv=1)

    # Flowing 2-segment cloak (for warrior & enemy; scholar shawl for Aldric)
    if role in ("warrior", "enemy"):
        add("CloakTop", "box", (0.44, 0.04, 0.50), (0, -0.16, 1.25), "Cloak_Upper", m_cloak, bevel=0.01)
        add("CloakBottom", "box", (0.54, 0.04, 0.62), (0, -0.22, 0.72), "Cloak_Lower", m_cloak, bevel=0.01)
        add("CloakTrim", "box", (0.55, 0.045, 0.05), (0, -0.22, 0.43), "Cloak_Lower", m_teal, bevel=0.005, subdiv=0)

    # Arms + Pauldrons + Vambraces + Gauntlets
    for side, sx in (("L", -1), ("R", 1)):
        if role != "aldric":
            add(f"Pauldron_{side}", "pauldron", (0.125, 0.115, 0.11), (sx * 0.26, 0, 1.50), f"UpperArm_{side}", m_steel, subdiv=1)
        add(f"UpperArmMesh_{side}", "limb", (0.058, 0.068, 0.28), (sx * 0.26, 0, 1.34), f"UpperArm_{side}", m_gambeson, subdiv=1)
        add(f"ForearmMesh_{side}", "limb", (0.050, 0.058, 0.26), (sx * 0.32, 0.02, 1.07), f"LowerArm_{side}", m_steel if role != "aldric" else m_gambeson, subdiv=1)
        add(f"HandMesh_{side}", "box", (0.065, 0.085, 0.10), (sx * 0.35, 0.06, 0.89), f"Hand_{side}", m_leather if role != "aldric" else m_skin, bevel=0.012)

    # Legs + Knee guards + Greaves + Boots
    for side, sx in (("L", -1), ("R", 1)):
        add(f"ThighMesh_{side}", "limb", (0.072, 0.092, 0.44), (sx * 0.115, 0, 0.72), f"Thigh_{side}", m_gambeson, subdiv=1)
        if role != "aldric":
            add(f"KneeGuard_{side}", "head", (0.068, 0.065, 0.072), (sx * 0.115, 0.05, 0.50), f"Shin_{side}", m_bronze, subdiv=1)
        add(f"Greave_{side}", "limb", (0.056, 0.068, 0.42), (sx * 0.12, -0.01, 0.29), f"Shin_{side}", m_steel if role != "aldric" else m_leather, subdiv=1)
        add(f"Boot_{side}", "box", (0.10, 0.23, 0.10), (sx * 0.12, 0.06, 0.05), f"Foot_{side}", m_leather, bevel=0.018)


def create_action(arm_obj, name, keyframes_dict):
    """
    keyframes_dict: { frame: { bone_name: (rx_deg, ry_deg, rz_deg) } }
    Also supports special key '__hips_z__' for vertical bounce/jump.
    """
    action = bpy.data.actions.new(name=name)
    action.use_fake_user = True
    arm_obj.animation_data_create()
    arm_obj.animation_data.action = action

    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='POSE')

    for pb in arm_obj.pose.bones:
        pb.rotation_mode = 'XYZ'

    for frame, pose in sorted(keyframes_dict.items()):
        # Reset all bones first
        for pb in arm_obj.pose.bones:
            pb.rotation_euler = (0.0, 0.0, 0.0)
            pb.location = (0.0, 0.0, 0.0)
        for bname, vals in pose.items():
            if bname == "__hips_z__":
                arm_obj.pose.bones["Hips"].location = (0.0, vals, 0.0)
                arm_obj.pose.bones["Hips"].keyframe_insert(data_path="location", frame=frame)
            elif bname in arm_obj.pose.bones:
                pb = arm_obj.pose.bones[bname]
                pb.rotation_euler = tuple(math.radians(a) for a in vals)
                pb.keyframe_insert(data_path="rotation_euler", frame=frame)

        # Insert zero keyframes on all bones at boundary frames so clips don't bleed
        for pb in arm_obj.pose.bones:
            pb.keyframe_insert(data_path="rotation_euler", frame=frame)

    bpy.ops.object.mode_set(mode='OBJECT')
    # Push to NLA track so glTF exporter exports EVERY action as a separate AnimationClip!
    track = arm_obj.animation_data.nla_tracks.new()
    track.name = name
    strip = track.strips.new(name, int(min(keyframes_dict.keys())), action)
    strip.name = name
    return action


def add_warrior_animations(arm_obj):
    # 1. Idle (breathing + slight cloak sway)
    create_action(arm_obj, "Idle", {
        1:  {"Chest": (2, 0, 0), "UpperArm_R": (8, 0, -6), "LowerArm_R": (18, 0, 0), "UpperArm_L": (10, 0, 8), "LowerArm_L": (24, 0, 0), "Cloak_Lower": (6, 0, 0)},
        25: {"Chest": (-2, 0, 0), "UpperArm_R": (6, 0, -8), "LowerArm_R": (20, 0, 0), "UpperArm_L": (8, 0, 10), "LowerArm_L": (26, 0, 0), "Cloak_Lower": (12, 0, 0)},
        50: {"Chest": (2, 0, 0), "UpperArm_R": (8, 0, -6), "LowerArm_R": (18, 0, 0), "UpperArm_L": (10, 0, 8), "LowerArm_L": (24, 0, 0), "Cloak_Lower": (6, 0, 0)},
    })
    # 2. Walk
    create_action(arm_obj, "Walk", {
        1:  {"__hips_z__": 0.0,  "Thigh_L": (24, 0, 0),  "Shin_L": (-10, 0, 0), "Thigh_R": (-22, 0, 0), "Shin_R": (-24, 0, 0), "UpperArm_R": (16, 0, -5), "UpperArm_L": (-14, 0, 6), "Chest": (4, -4, 0), "Cloak_Lower": (14, 0, 0)},
        15: {"__hips_z__": 0.03, "Thigh_L": (-22, 0, 0), "Shin_L": (-24, 0, 0), "Thigh_R": (24, 0, 0),  "Shin_R": (-10, 0, 0), "UpperArm_R": (-14, 0, -5), "UpperArm_L": (16, 0, 6), "Chest": (4, 4, 0), "Cloak_Lower": (18, 0, 0)},
        30: {"__hips_z__": 0.0,  "Thigh_L": (24, 0, 0),  "Shin_L": (-10, 0, 0), "Thigh_R": (-22, 0, 0), "Shin_R": (-24, 0, 0), "UpperArm_R": (16, 0, -5), "UpperArm_L": (-14, 0, 6), "Chest": (4, -4, 0), "Cloak_Lower": (14, 0, 0)},
    })
    # 3. Run
    create_action(arm_obj, "Run", {
        1:  {"__hips_z__": 0.04, "Thigh_L": (42, 0, 0),  "Shin_L": (-18, 0, 0), "Thigh_R": (-38, 0, 0), "Shin_R": (-42, 0, 0), "UpperArm_R": (28, 0, -8), "LowerArm_R": (42, 0, 0), "UpperArm_L": (-26, 0, 8), "LowerArm_L": (38, 0, 0), "Chest": (10, -8, 0), "Cloak_Upper": (18, 0, 0), "Cloak_Lower": (28, 0, 0)},
        10: {"__hips_z__": 0.04, "Thigh_L": (-38, 0, 0), "Shin_L": (-42, 0, 0), "Thigh_R": (42, 0, 0),  "Shin_R": (-18, 0, 0), "UpperArm_R": (-26, 0, -8), "LowerArm_R": (38, 0, 0), "UpperArm_L": (28, 0, 8), "LowerArm_L": (42, 0, 0), "Chest": (10, 8, 0), "Cloak_Upper": (22, 0, 0), "Cloak_Lower": (34, 0, 0)},
        20: {"__hips_z__": 0.04, "Thigh_L": (42, 0, 0),  "Shin_L": (-18, 0, 0), "Thigh_R": (-38, 0, 0), "Shin_R": (-42, 0, 0), "UpperArm_R": (28, 0, -8), "LowerArm_R": (42, 0, 0), "UpperArm_L": (-26, 0, 8), "LowerArm_L": (38, 0, 0), "Chest": (10, -8, 0), "Cloak_Upper": (18, 0, 0), "Cloak_Lower": (28, 0, 0)},
    })
    # 4. Sprint
    create_action(arm_obj, "Sprint", {
        1:  {"__hips_z__": 0.06, "Thigh_L": (54, 0, 0),  "Shin_L": (-22, 0, 0), "Thigh_R": (-48, 0, 0), "Shin_R": (-54, 0, 0), "UpperArm_R": (38, 0, -10), "LowerArm_R": (55, 0, 0), "UpperArm_L": (-35, 0, 10), "LowerArm_L": (50, 0, 0), "Chest": (16, -10, 0), "Cloak_Upper": (28, 0, 0), "Cloak_Lower": (44, 0, 0)},
        8:  {"__hips_z__": 0.06, "Thigh_L": (-48, 0, 0), "Shin_L": (-54, 0, 0), "Thigh_R": (54, 0, 0),  "Shin_R": (-22, 0, 0), "UpperArm_R": (-35, 0, -10), "LowerArm_R": (50, 0, 0), "UpperArm_L": (38, 0, 10), "LowerArm_L": (55, 0, 0), "Chest": (16, 10, 0), "Cloak_Upper": (32, 0, 0), "Cloak_Lower": (48, 0, 0)},
        16: {"__hips_z__": 0.06, "Thigh_L": (54, 0, 0),  "Shin_L": (-22, 0, 0), "Thigh_R": (-48, 0, 0), "Shin_R": (-54, 0, 0), "UpperArm_R": (38, 0, -10), "LowerArm_R": (55, 0, 0), "UpperArm_L": (-35, 0, 10), "LowerArm_L": (50, 0, 0), "Chest": (16, -10, 0), "Cloak_Upper": (28, 0, 0), "Cloak_Lower": (44, 0, 0)},
    })
    # 5. Jump
    create_action(arm_obj, "Jump", {
        1:  {"__hips_z__": -0.06, "Thigh_L": (25, 0, 0), "Shin_L": (-40, 0, 0), "Thigh_R": (25, 0, 0), "Shin_R": (-40, 0, 0), "Chest": (12, 0, 0)},
        10: {"__hips_z__": 0.12,  "Thigh_L": (35, 0, 0), "Shin_L": (-45, 0, 0), "Thigh_R": (-15, 0, 0), "Shin_R": (-25, 0, 0), "UpperArm_R": (45, 0, -20), "UpperArm_L": (45, 0, 20), "Cloak_Lower": (38, 0, 0)},
        22: {"__hips_z__": 0.0,   "Thigh_L": (10, 0, 0), "Shin_L": (-15, 0, 0), "Thigh_R": (10, 0, 0), "Shin_R": (-15, 0, 0)},
    })
    # 6. AttackLight (crisp diagonal slash)
    create_action(arm_obj, "AttackLight", {
        1:  {"Chest": (4, -22, 0), "UpperArm_R": (65, 25, -35), "LowerArm_R": (35, 0, 0), "UpperArm_L": (25, 0, 20)},
        7:  {"Chest": (12, 34, 0), "UpperArm_R": (95, -45, 30), "LowerArm_R": (15, 0, 0), "UpperArm_L": (15, 0, 28), "Cloak_Lower": (25, 0, 0)},
        16: {"Chest": (2, 0, 0),   "UpperArm_R": (10, 0, -6),   "LowerArm_R": (18, 0, 0)},
    })
    # 7. AttackHeavy (overhead cleave)
    create_action(arm_obj, "AttackHeavy", {
        1:  {"Chest": (-10, -25, 0), "UpperArm_R": (135, 10, -15), "LowerArm_R": (30, 0, 0), "UpperArm_L": (40, 0, 25)},
        11: {"Chest": (24, 28, 0),   "UpperArm_R": (25, -35, 25),  "LowerArm_R": (12, 0, 0), "Cloak_Upper": (22, 0, 0), "Cloak_Lower": (35, 0, 0)},
        24: {"Chest": (2, 0, 0),     "UpperArm_R": (10, 0, -6),    "LowerArm_R": (18, 0, 0)},
    })
    # 8. Block (raise left shield forward)
    create_action(arm_obj, "Block", {
        1:  {"Chest": (6, 18, 0), "UpperArm_L": (65, 32, -12), "LowerArm_L": (52, 0, 0), "UpperArm_R": (-10, 0, -15), "Thigh_L": (16, 0, 0), "Shin_L": (-18, 0, 0)},
        20: {"Chest": (6, 18, 0), "UpperArm_L": (65, 32, -12), "LowerArm_L": (52, 0, 0), "UpperArm_R": (-10, 0, -15), "Thigh_L": (16, 0, 0), "Shin_L": (-18, 0, 0)},
    })
    # 9. Dodge (low roll/dash forward)
    create_action(arm_obj, "Dodge", {
        1:  {"__hips_z__": -0.22, "Spine": (28, 0, 0), "Chest": (32, 0, 0), "Thigh_L": (48, 0, 0), "Shin_L": (-65, 0, 0), "Cloak_Upper": (40, 0, 0)},
        10: {"__hips_z__": -0.18, "Spine": (20, 0, 0), "Chest": (24, 0, 0), "Thigh_R": (48, 0, 0), "Shin_R": (-60, 0, 0), "Cloak_Lower": (50, 0, 0)},
        18: {"__hips_z__": 0.0,   "Spine": (0, 0, 0),  "Chest": (2, 0, 0)},
    })
    # 10. Hit (recoil)
    create_action(arm_obj, "Hit", {
        1:  {"Chest": (-18, -14, 0), "Head": (-16, 0, 0), "UpperArm_R": (-20, 0, -25), "UpperArm_L": (-20, 0, 25)},
        12: {"Chest": (2, 0, 0),     "Head": (0, 0, 0)},
    })
    # 11. Interact (salute / gesture)
    create_action(arm_obj, "Interact", {
        1:  {"Chest": (6, 0, 0), "UpperArm_R": (48, -10, 0), "LowerArm_R": (35, 0, 0)},
        18: {"Chest": (2, 0, 0), "UpperArm_R": (8, 0, -6), "LowerArm_R": (18, 0, 0)},
    })
    # 12. Victory (sword raised high)
    create_action(arm_obj, "Victory", {
        1:  {"Chest": (-6, 0, 0), "UpperArm_R": (148, 0, -12), "LowerArm_R": (10, 0, 0), "Head": (-10, 0, 0)},
        30: {"Chest": (-8, 0, 0), "UpperArm_R": (154, 0, -14), "LowerArm_R": (8, 0, 0),  "Head": (-12, 0, 0)},
    })
    # 13. Defeat (kneel & collapse)
    create_action(arm_obj, "Defeat", {
        1:  {"__hips_z__": 0.0,   "Chest": (10, 0, 0)},
        14: {"__hips_z__": -0.45, "Chest": (42, 0, 0), "Thigh_L": (65, 0, 0), "Shin_L": (-95, 0, 0), "Thigh_R": (65, 0, 0), "Shin_R": (-95, 0, 0), "Head": (32, 0, 0)},
        28: {"__hips_z__": -0.68, "Chest": (78, 0, 0), "Head": (45, 0, 0), "UpperArm_R": (20, 0, -45), "UpperArm_L": (20, 0, 45)},
    })


def build_character(filename, role):
    clear_scene()
    arm_obj = build_armature()
    populate_character_geometry(arm_obj, role=role)
    if role == "warrior":
        add_warrior_animations(arm_obj)
    elif role == "enemy":
        # Reuse core combat & locomotion animations
        add_warrior_animations(arm_obj)
    else:
        create_action(arm_obj, "Idle", {
            1:  {"Chest": (2, 0, 0), "UpperArm_R": (10, 0, -6), "LowerArm_R": (25, 0, 0), "UpperArm_L": (10, 0, 6), "LowerArm_L": (25, 0, 0)},
            28: {"Chest": (-2, 4, 0), "UpperArm_R": (14, 0, -8), "LowerArm_R": (32, 0, 0), "UpperArm_L": (8, 0, 6), "LowerArm_L": (22, 0, 0)},
            56: {"Chest": (2, 0, 0), "UpperArm_R": (10, 0, -6), "LowerArm_R": (25, 0, 0), "UpperArm_L": (10, 0, 6), "LowerArm_L": (25, 0, 0)},
        })
        create_action(arm_obj, "Talk", {
            1:  {"Chest": (4, 0, 0), "UpperArm_R": (32, -12, -8), "LowerArm_R": (48, 0, 0), "Head": (4, -6, 0)},
            16: {"Chest": (2, 5, 0), "UpperArm_L": (34, 12, 8),   "LowerArm_L": (46, 0, 0), "Head": (-3, 8, 0)},
            32: {"Chest": (4, 0, 0), "UpperArm_R": (32, -12, -8), "LowerArm_R": (48, 0, 0), "Head": (4, -6, 0)},
        })

    # Orient armature so character front faces -Y in Blender (= +Z forward in Three.js!)
    # This ensures third-person camera behind player sees the warrior's armored back & cloak.
    arm_obj.rotation_euler = (0.0, 0.0, math.pi)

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
    print("EXPORTED CHARACTER:", out_path, os.path.getsize(out_path))


if __name__ == "__main__":
    build_character("guerreiro_ordem.glb", "warrior")
    build_character("sentinela_inimigo.glb", "enemy")
    build_character("mestre_aldric.glb", "aldric")
    print("ALL RIGGED CHARACTERS EXPORTED SUCCESSFULLY.")
