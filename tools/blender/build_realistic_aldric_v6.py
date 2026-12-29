"""
v6.0 Vertical Slice — Realistic 1:7.5 Adult Human Mestre Aldric (Innkeeper)
Eliminates the cartoonish npc_innkeeper.glb 100%!
Uses the sculpted realistic adult human anatomy, bearded face, hands, boots, and medieval
tunic from warrior_knight.glb (removing sword & shield cleanly) and tailors it with warm
medieval innkeeper PBR materials (dark-brown leather apron, cream linen tunic, weathered
cloth hood/hair, leather belt & boots) + welcoming Idle/Talk animations.
"""
import math
import os
import bpy
import bmesh
from mathutils import Vector, Euler

ROOT = "/home/antigravity/ordem-do-saber"
HERO_DIR = os.path.join(ROOT, "assets", "hero_v4")
CHARS_DIR = os.path.join(ROOT, "assets", "characters")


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


def make_mat(name, color, roughness=0.84, metallic=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return m


def build_realistic_human_aldric():
    import sys
    sys.path.insert(0, os.path.dirname(__file__))
    import build_hero_warrior_v41 as base_rig

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(HERO_DIR, "warrior_knight.glb"))
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for m in meshes:
        m.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    body = bpy.context.active_object
    body.name = "mestre_aldric_realistic_v6"
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Normalize to realistic 1.79m adult human height facing -Y (Three.js +Z forward)
    mn, mx = get_bounds([body])
    sc = 1.79 / max(0.01, (mx - mn).z)
    body.scale = (sc, sc, sc)
    bpy.ops.object.transform_apply(scale=True)
    body.rotation_euler = Euler((0, 0, math.pi), "XYZ")
    bpy.ops.object.transform_apply(rotation=True)
    mn, mx = get_bounds([body])
    body.location = Vector((-(mn.x + mx.x) * 0.5, -(mn.y + mx.y) * 0.5, -mn.z))
    bpy.ops.object.transform_apply(location=True)

    # Remove only protruding sword blade (x < -0.34) and outer kite shield (x > 0.36) while preserving full arms & sleeves!
    bm = bmesh.new()
    bm.from_mesh(body.data)
    del_v = []
    for v in bm.verts:
        nz = v.co.z / 1.79
        if v.co.x < -0.34 and nz < 0.56:
            del_v.append(v)
        elif v.co.x > 0.36 and nz < 0.72:
            del_v.append(v)
    if del_v:
        bmesh.ops.delete(bm, geom=del_v, context="VERTS")
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.005)
    bm.normal_update()
    bm.to_mesh(body.data)
    bm.free()

    # Keep the original realistic sculpted face/skin texture intact on the head,
    # and assign tailored warm medieval innkeeper PBR materials (weathered oatmeal linen, dark saddle leather)
    orig_mat = body.data.materials[0] if len(body.data.materials) > 0 else make_mat("MAT_OrigFace", (0.52, 0.38, 0.28, 1.0), 0.76)
    mat_linen = make_mat("MAT_AldricLinenV6", (0.40, 0.34, 0.27, 1.0), roughness=0.92, metallic=0.0)
    mat_apron = make_mat("MAT_AldricLeatherApronV6", (0.16, 0.09, 0.05, 1.0), roughness=0.78, metallic=0.04)
    mat_hood = make_mat("MAT_AldricWoolCowlV6", (0.17, 0.12, 0.08, 1.0), roughness=0.90, metallic=0.0)
    mat_boots = make_mat("MAT_AldricBootsV6", (0.10, 0.07, 0.05, 1.0), roughness=0.82, metallic=0.04)

    body.data.materials.clear()
    for m in (orig_mat, mat_linen, mat_apron, mat_hood, mat_boots):
        body.data.materials.append(m)

    for poly in body.data.polygons:
        c = poly.center
        nz = c.z / 1.79
        if nz > 0.855:
            # Keep original realistic sculpted face on front (-Y), warm dark-brown wool cap/hair on back/top
            poly.material_index = 0 if (c.y < -0.01 and nz < 0.935) else 3
        elif nz > 0.76:
            poly.material_index = 3  # Medieval brown wool shoulders/cowl
        elif nz > 0.24:
            if abs(c.x) > 0.16:
                poly.material_index = 1  # Warm cream linen sleeves
            else:
                # Front leather apron over medieval linen tunic
                poly.material_index = 2 if c.y < 0.06 else 1
        else:
            poly.material_index = 4  # Dark leather boots & wool hose

    arm = base_rig.build_humanoid_armature("mestre_aldric_v6", height=1.79, with_cape=False)
    base_rig.assign_smooth_bone_weights(body, arm, is_cloak=False)
    base_rig.author_skeletal_animations(arm, with_cape=False)
    if "Idle" in bpy.data.actions and arm.animation_data:
        arm.animation_data.action = bpy.data.actions["Idle"]
        bpy.context.scene.frame_set(1)

    out = os.path.join(CHARS_DIR, "mestre_aldric.glb")
    bpy.ops.export_scene.gltf(
        filepath=out, export_format="GLB", export_yup=True,
        export_skins=True, export_animations=True, export_nla_strips=True,
    )
    print(f"EXPORTED REALISTIC 1:7.5 HUMAN MESTRE ALDRIC v6.0: {out} ({os.path.getsize(out) // 1024} KB)", flush=True)


if __name__ == "__main__":
    build_realistic_human_aldric()
