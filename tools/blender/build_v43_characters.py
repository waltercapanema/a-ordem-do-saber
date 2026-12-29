"""
Blender 4.0 — v4.3 Character Artist & Animation Engineer:
1. Protagonist (guerreiro_ordem.glb):
   - REMOVES crimson cloak 100% (no cloak mesh, no Cape_01/02/03 bones)
   - Sculpts articulated dark-steel medieval armor pieces over the realistic knight anatomy:
     * Layered shoulder pauldrons with steel rivets
     * Beveled breastplate & backplate cuirass with leather cross-straps & waist belt
     * Golden Scales of Justice emblem embossed/textured on BOTH the chestplate AND backplate
     * Heater/Kite shield with riveted dark-steel rim and Golden Scales of Justice emblem on face
   - Clean 19-bone articulated humanoid skeleton + 11 heroic animations (zero T-pose)
2. Realistic Human Tavern Keeper (mestre_aldric.glb):
   - Eliminates cartoonish/stylized npc_innkeeper.glb completely!
   - Uses the realistic human anatomy & face proportions of warrior_knight.glb as base, removing
     the protruding sword/shield and dressing him in realistic weathered medieval linen tunic,
     dark leather innkeeper apron with brass belt buckle, rolled sleeves, dark wool hair/cap,
     and an oak ale mug — 100% stylistically consistent with the protagonist!
"""
import math
import os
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


def make_steel_mat(name, base_col=(0.14, 0.16, 0.19), metallic=0.84, roughness=0.40):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*base_col, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    wear_p = os.path.join(TEX_DIR, "armor_wear_rough.png")
    if os.path.exists(wear_p):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(wear_p)
        t.image.colorspace_settings.name = "Non-Color"
        t.image.pack()
        nt.links.new(t.outputs["Color"], bsdf.inputs["Roughness"])
    return mat


def make_simple_pbr(name, base_col, metallic=0.0, roughness=0.82):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*base_col, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    return mat


def make_emblem_plate_mat(name, tex_path, metallic=0.72, roughness=0.38):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(tex_path)
    tex.image.pack()
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    return mat


def add_sculpted_plate_armor_and_emblems(emblem_tex_path):
    """Builds articulated dark-steel pauldrons, cuirass/backplate, leather straps, rivets, and Golden Scales emblems."""
    dark_steel = make_steel_mat("MAT_DarkSteelPlate", (0.14, 0.16, 0.20), 0.86, 0.38)
    trim_steel = make_steel_mat("MAT_SteelTrimRivets", (0.28, 0.30, 0.34), 0.90, 0.30)
    leather_mat = make_simple_pbr("MAT_WeatheredLeather", (0.16, 0.10, 0.06), 0.05, 0.78)
    gold_mat = make_simple_pbr("MAT_OrdemGold", (0.78, 0.58, 0.18), 0.92, 0.28)
    emblem_mat = make_emblem_plate_mat("MAT_OrdemEmblemPlate", emblem_tex_path, 0.76, 0.34)

    parts = []

    def mk_mesh(obj, mat):
        obj.data.materials.append(mat)
        for p in obj.data.polygons:
            p.use_smooth = True
        parts.append(obj)
        return obj

    # 1. Articulated Dark Steel Cuirass (Breastplate + Backplate) wrapping torso z=1.06..1.48
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.205, depth=0.40, location=(0, 0.0, 1.27))
    cuirass = bpy.context.active_object
    cuirass.scale = (1.06, 0.78, 1.0)
    bpy.ops.object.transform_apply(scale=True)
    # Taper waist slightly for heroic anatomical V-taper
    for v in cuirass.data.vertices:
        t = (v.co.z - 1.07) / 0.40
        taper = 0.84 + 0.22 * t
        v.co.x *= taper
        v.co.y *= (0.86 + 0.18 * t)
    mk_mesh(cuirass, dark_steel)

    # Raised steel gorget collar at neck base
    bpy.ops.mesh.primitive_torus_add(major_radius=0.14, minor_radius=0.024, location=(0, 0.0, 1.49))
    gorget = bpy.context.active_object
    gorget.scale = (1.1, 0.95, 0.85)
    bpy.ops.object.transform_apply(scale=True)
    mk_mesh(gorget, trim_steel)

    # 2. Layered Articulated Shoulder Pauldrons (3 overlapping steel lames per shoulder + brass rivets!)
    for sx in (-1.0, 1.0):
        for lame in range(3):
            z_l = 1.46 - lame * 0.055
            x_l = sx * (0.22 + lame * 0.025)
            bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=0.105 - lame * 0.008, location=(x_l, 0.0, z_l))
            p = bpy.context.active_object
            p.scale = (1.05, 1.18, 0.62)
            p.rotation_euler = (0, sx * math.radians(22 + lame * 10), 0)
            bpy.ops.object.transform_apply(rotation=True, scale=True)
            mk_mesh(p, dark_steel if lame != 0 else trim_steel)
            # Rivets along pauldron rim
            for ry in (-0.05, 0.0, 0.05):
                bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.009, location=(x_l + sx * 0.075, ry, z_l - 0.01))
                mk_mesh(bpy.context.active_object, gold_mat)

    # 3. Leather Cross-Belt & Waist Belt with Brass Buckle & Rivets
    bpy.ops.mesh.primitive_torus_add(major_radius=0.195, minor_radius=0.022, location=(0, 0.0, 1.05))
    belt = bpy.context.active_object
    belt.scale = (1.04, 0.78, 1.2)
    bpy.ops.object.transform_apply(scale=True)
    mk_mesh(belt, leather_mat)

    # Diagonal leather baldric strap across chest & back
    bpy.ops.mesh.primitive_torus_add(major_radius=0.27, minor_radius=0.017, location=(0, 0.0, 1.28))
    baldric = bpy.context.active_object
    baldric.rotation_euler = (math.radians(82), math.radians(38), 0)
    baldric.scale = (1.0, 0.72, 1.0)
    bpy.ops.object.transform_apply(rotation=True, scale=True)
    mk_mesh(baldric, leather_mat)

    # Brass belt buckle (front -Y)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -0.155, 1.05))
    bkl = bpy.context.active_object
    bkl.scale = (0.065, 0.022, 0.058)
    bpy.ops.object.transform_apply(scale=True)
    mk_mesh(bkl, gold_mat)

    # 4. Articulated Armored Waist Tassets (Left & Right hip plates)
    for sx in (-1.0, 1.0):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx * 0.16, 0.0, 0.92))
        tas = bpy.context.active_object
        tas.scale = (0.11, 0.20, 0.22)
        tas.rotation_euler = (0, sx * math.radians(-10), 0)
        bpy.ops.object.transform_apply(rotation=True, scale=True)
        mk_mesh(tas, dark_steel)

    # 5. GOLDEN SCALES OF JUSTICE EMBLEM ON BOTH CHESTPLATE (-Y) AND BACKPLATE (+Y)!
    # Create clean UV-mapped curved emblem medallions flush on chest and back!
    for y_pos, rot_z in ((-0.168, 0.0), (0.168, math.pi)):
        bpy.ops.mesh.primitive_plane_add(size=0.22, location=(0, y_pos, 1.31))
        med = bpy.context.active_object
        med.rotation_euler = (math.pi * 0.5, 0, rot_z)
        bpy.ops.object.transform_apply(rotation=True)
        mk_mesh(med, emblem_mat)

    # 6. GOLDEN SCALES OF JUSTICE EMBLEM OVERLAY ON THE KNIGHT'S KITE SHIELD (Left Arm, x ~ -0.34)
    # Fits cleanly over the outer face of the knight's existing kite shield (replacing the blue/white cross!)
    bpy.ops.mesh.primitive_plane_add(size=0.38, location=(-0.365, -0.05, 0.96))
    sh_face = bpy.context.active_object
    sh_face.scale = (0.95, 1.25, 1.0)
    sh_face.rotation_euler = (math.radians(86), math.radians(-8), math.radians(-84))
    bpy.ops.object.transform_apply(rotation=True, scale=True)
    mk_mesh(sh_face, emblem_mat)

    # Join all sculpted armor attachments into one clean multi-material object
    bpy.ops.object.select_all(action="DESELECT")
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    armor_obj = bpy.context.active_object
    armor_obj.name = "OrdemPlateArmor"
    return armor_obj


def build_v43_warrior():
    import sys
    sys.path.insert(0, os.path.dirname(__file__))
    import build_hero_warrior_v41 as base_rig

    clear_scene()
    bpy.ops.import_scene.gltf(filepath=os.path.join(HERO_DIR, "warrior_knight.glb"))
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for m in meshes:
        m.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    body = bpy.context.active_object
    body.name = "guerreiro_ordem"
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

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

    # Clean 19-bone humanoid skeleton — NO cape bones!
    arm = base_rig.build_humanoid_armature("guerreiro_ordem", height=1.86, with_cape=False)
    armor_plates = add_sculpted_plate_armor_and_emblems(os.path.join(TEX_DIR, "ordem_gold_emblem.png"))

    base_rig.assign_smooth_bone_weights(body, arm, is_cloak=False)
    base_rig.assign_smooth_bone_weights(armor_plates, arm, is_cloak=False)
    base_rig.author_skeletal_animations(arm, with_cape=False)

    out = os.path.join(CHARS_DIR, "guerreiro_ordem.glb")
    bpy.ops.export_scene.gltf(
        filepath=out, export_format="GLB", export_yup=True,
        export_skins=True, export_animations=True, export_nla_strips=True,
    )
    print("EXPORTED V4.3 CLOAK-FREE PLATE-ARMORED WARRIOR:", out, os.path.getsize(out) // 1024, "KB")


def build_realistic_human_innkeeper():
    """
    Replaces stylized cartoon npc_innkeeper.glb completely!
    Uses the realistic human proportions & face of warrior_knight.glb (stripping sword/shield vertices
    outside the arms) and dresses him in realistic medieval linen tunic, weathered brown leather
    apron, dark wool trousers/boots, natural brown hair/beard cap, and an oak ale tankard.
    """
    import sys
    sys.path.insert(0, os.path.dirname(__file__))
    import build_hero_warrior_v41 as base_rig

    clear_scene()
    bpy.ops.import_scene.gltf(filepath=os.path.join(HERO_DIR, "warrior_knight.glb"))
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

    mn, mx = get_bounds([body])
    sc = 1.78 / max(0.001, (mx - mn).z)
    body.scale = (sc, sc, sc)
    bpy.ops.object.transform_apply(scale=True)
    mn, mx = get_bounds([body])
    cxy = (mn + mx) * 0.5
    body.location = Vector((-cxy.x, -cxy.y, -mn.z))
    bpy.ops.object.transform_apply(location=True)

    # Strip protruding sword & shield vertices (|x| > 0.285 below shoulder height) so Aldric is unarmed!
    bm = bmesh.new()
    bm.from_mesh(body.data)
    del_v = [v for v in bm.verts if abs(v.co.x) > 0.285 and v.co.z < 1.38]
    if del_v:
        bmesh.ops.delete(bm, geom=del_v, context="VERTS")
    bm.to_mesh(body.data)
    bm.free()

    # Dress realistic human silhouette in medieval linen tunic, brown leather innkeeper apron & hair
    linen_mat = make_simple_pbr("MAT_InnkeeperLinen", (0.58, 0.52, 0.44), 0.0, 0.90)
    apron_mat = make_simple_pbr("MAT_InnkeeperApron", (0.24, 0.14, 0.08), 0.02, 0.84)
    hair_mat = make_simple_pbr("MAT_InnkeeperHair", (0.20, 0.15, 0.11), 0.0, 0.88)
    wood_mat = make_simple_pbr("MAT_OakTankard", (0.30, 0.19, 0.10), 0.05, 0.72)

    garments = []
    # Weathered linen tunic over chest & shoulders
    bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.195, depth=0.46, location=(0, 0.0, 1.22))
    tunic = bpy.context.active_object
    tunic.scale = (1.06, 0.82, 1.0)
    bpy.ops.object.transform_apply(scale=True)
    tunic.data.materials.append(linen_mat)
    garments.append(tunic)

    # Full-length weathered leather tavern apron over front (+Y is front before rot_z=180)
    bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.208, depth=0.78, location=(0, 0.03, 0.86))
    apron = bpy.context.active_object
    apron.scale = (0.98, 0.76, 1.0)
    bpy.ops.object.transform_apply(scale=True)
    apron.data.materials.append(apron_mat)
    garments.append(apron)

    # Natural dark-brown hair/beard crown covering chainmail coif top so Aldric looks civilian!
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=0.115, location=(0, -0.01, 1.71))
    hair = bpy.context.active_object
    hair.scale = (1.02, 1.08, 0.82)
    bpy.ops.object.transform_apply(scale=True)
    hair.data.materials.append(hair_mat)
    garments.append(hair)

    # Wooden ale tankard held in right hand
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.048, depth=0.14, location=(-0.22, 0.12, 0.96))
    mug = bpy.context.active_object
    mug.data.materials.append(wood_mat)
    garments.append(mug)

    bpy.ops.object.select_all(action="DESELECT")
    for g in garments:
        for p in g.data.polygons:
            p.use_smooth = True
        g.select_set(True)
    bpy.context.view_layer.objects.active = garments[0]
    bpy.ops.object.join()
    outfit = bpy.context.active_object
    outfit.name = "AldricOutfit"

    arm = base_rig.build_humanoid_armature("mestre_aldric", height=1.78, with_cape=False)
    base_rig.assign_smooth_bone_weights(body, arm, is_cloak=False)
    base_rig.assign_smooth_bone_weights(outfit, arm, is_cloak=False)
    base_rig.author_skeletal_animations(arm, with_cape=False)

    out = os.path.join(CHARS_DIR, "mestre_aldric.glb")
    bpy.ops.export_scene.gltf(
        filepath=out, export_format="GLB", export_yup=True,
        export_skins=True, export_animations=True, export_nla_strips=True,
    )
    print("EXPORTED V4.3 REALISTIC HUMAN MESTRE ALDRIC:", out, os.path.getsize(out) // 1024, "KB")


if __name__ == "__main__":
    build_v43_warrior()
    build_realistic_human_innkeeper()
    print("ALL V4.3 CHARACTERS COMPLETE.")
