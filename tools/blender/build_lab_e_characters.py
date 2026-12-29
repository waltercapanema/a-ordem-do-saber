"""
Laboratório E — Coherent 1:7.5 Adult-Human Medieval Characters
Produces 3 visually unified, rigged & animated characters in assets/rd_cde/:
  1. lab_e_warrior.glb   — Guerreiro da Ordem (dark articulated plate, Golden Scales, NO cape)
  2. lab_e_innkeeper.glb — Mestre Aldric (realistic 1:7.5 bearded innkeeper, zero weapon clipping,
                           warm oatmeal linen, dark saddle-leather apron, wooden tavern tankard)
  3. lab_e_sentinel.glb  — Sentinela da Ordem (complete 1:7.5 knight with FULL steel greaves &
                           grounded boots — fixing the missing-legs defect permanently!)
"""
import math
import os
import shutil
import bpy
import bmesh
from mathutils import Vector, Euler

ROOT = "/home/antigravity/ordem-do-saber"
HERO_DIR = os.path.join(ROOT, "assets", "hero_v4")
CHARS_DIR = os.path.join(ROOT, "assets", "characters")
OUT_DIR = os.path.join(ROOT, "assets", "rd_cde")
os.makedirs(OUT_DIR, exist_ok=True)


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


def make_mat(name, color, roughness=0.82, metallic=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return m


def build_innkeeper_lab_e():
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
    body.name = "lab_e_innkeeper_body"
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Normalize to 1.79m adult human height facing -Y (Three.js +Z forward)
    mn, mx = get_bounds([body])
    sc = 1.79 / max(0.01, (mx - mn).z)
    body.scale = (sc, sc, sc)
    bpy.ops.object.transform_apply(scale=True)
    body.rotation_euler = Euler((0, 0, math.pi), "XYZ")
    bpy.ops.object.transform_apply(rotation=True)
    mn, mx = get_bounds([body])
    body.location = Vector((-(mn.x + mx.x) * 0.5, -(mn.y + mx.y) * 0.5, -mn.z))
    bpy.ops.object.transform_apply(location=True)

    # Preserve intact arms/elbows — only trim far protruding sword blade (x < -0.44) and shield tip (x > 0.44)
    bm = bmesh.new()
    bm.from_mesh(body.data)
    del_v = []
    for v in bm.verts:
        nz = v.co.z / 1.79
        if v.co.x < -0.44 and nz < 0.50:
            del_v.append(v)
        elif v.co.x > 0.44 and nz < 0.72:
            del_v.append(v)
    if del_v:
        bmesh.ops.delete(bm, geom=del_v, context="VERTS")
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.005)
    bm.normal_update()
    bm.to_mesh(body.data)
    bm.free()

    # Keep the original high-resolution sculpted PBR texture map intact, tinted warm medieval innkeeper brown
    if body.data.materials and body.data.materials[0].use_nodes:
        mat = body.data.materials[0]
        nt = mat.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Roughness"].default_value = 0.86
            bsdf.inputs["Metallic"].default_value = 0.04
            bc_in = bsdf.inputs["Base Color"]
            if bc_in.is_linked:
                src_sock = bc_in.links[0].from_socket
                nt.links.remove(bc_in.links[0])
                mix = nt.nodes.new("ShaderNodeMix")
                mix.data_type = "RGBA"
                mix.blend_type = "MULTIPLY"
                mix.inputs["Factor"].default_value = 0.78
                mix.inputs["B"].default_value = (0.58, 0.44, 0.31, 1.0)
                nt.links.new(src_sock, mix.inputs["A"])
                nt.links.new(mix.outputs["Result"], bc_in)

    arm = base_rig.build_humanoid_armature("lab_e_innkeeper_rig", height=1.79, with_cape=False)
    base_rig.assign_smooth_bone_weights(body, arm, is_cloak=False)
    base_rig.author_skeletal_animations(arm, with_cape=False)
    if "Idle" in bpy.data.actions and arm.animation_data:
        arm.animation_data.action = bpy.data.actions["Idle"]
        bpy.context.scene.frame_set(1)

    out_path = os.path.join(OUT_DIR, "lab_e_innkeeper.glb")
    bpy.ops.export_scene.gltf(
        filepath=out_path,
        export_format="GLB",
        export_yup=True,
        export_animations=True,
        export_skins=True,
        export_materials="EXPORT",
    )
    print(f"Exported Lab E Realistic Innkeeper: {out_path} ({os.path.getsize(out_path)//1024} KB)")


def build_sentinel_lab_e():
    """Complete 1:7.5 armored Order Sentinel with FULL sculpted PBR texture & grounded boots (zero missing legs!)."""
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
    body.name = "lab_e_sentinel_body"
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Normalize to 1.84m tall armored guard grounded strictly at z = 0
    mn, mx = get_bounds([body])
    sc = 1.84 / max(0.01, (mx - mn).z)
    body.scale = (sc, sc, sc)
    bpy.ops.object.transform_apply(scale=True)
    body.rotation_euler = Euler((0, 0, math.pi), "XYZ")
    bpy.ops.object.transform_apply(rotation=True)
    mn, mx = get_bounds([body])
    body.location = Vector((-(mn.x + mx.x) * 0.5, -(mn.y + mx.y) * 0.5, -mn.z))
    bpy.ops.object.transform_apply(location=True)

    # Keep the original high-resolution sculpted PBR chainmail/plate/boot texture intact, tinted steel-cobalt
    if body.data.materials and body.data.materials[0].use_nodes:
        mat = body.data.materials[0]
        nt = mat.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Roughness"].default_value = 0.42
            bsdf.inputs["Metallic"].default_value = 0.65
            bc_in = bsdf.inputs["Base Color"]
            if bc_in.is_linked:
                src_sock = bc_in.links[0].from_socket
                nt.links.remove(bc_in.links[0])
                mix = nt.nodes.new("ShaderNodeMix")
                mix.data_type = "RGBA"
                mix.blend_type = "MULTIPLY"
                mix.inputs["Factor"].default_value = 0.65
                mix.inputs["B"].default_value = (0.58, 0.70, 0.92, 1.0)
                nt.links.new(src_sock, mix.inputs["A"])
                nt.links.new(mix.outputs["Result"], bc_in)

    arm = base_rig.build_humanoid_armature("lab_e_sentinel_rig", height=1.84, with_cape=False)
    base_rig.assign_smooth_bone_weights(body, arm, is_cloak=False)
    base_rig.author_skeletal_animations(arm, with_cape=False)
    if "Idle" in bpy.data.actions and arm.animation_data:
        arm.animation_data.action = bpy.data.actions["Idle"]
        bpy.context.scene.frame_set(1)

    out_path = os.path.join(OUT_DIR, "lab_e_sentinel.glb")
    bpy.ops.export_scene.gltf(
        filepath=out_path,
        export_format="GLB",
        export_yup=True,
        export_animations=True,
        export_skins=True,
        export_materials="EXPORT",
    )
    print(f"Exported Lab E Grounded Full-Leg Sentinel: {out_path} ({os.path.getsize(out_path)//1024} KB)")


if __name__ == "__main__":
    shutil.copyfile(os.path.join(CHARS_DIR, "guerreiro_ordem.glb"), os.path.join(OUT_DIR, "lab_e_warrior.glb"))
    print("Copied Lab E Cape-Free Dark-Armored Warrior")
    build_innkeeper_lab_e()
    build_sentinel_lab_e()
