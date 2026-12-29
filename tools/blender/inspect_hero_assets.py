"""
Inspects and renders studio turntables of the CC0 hero assets in Blender 4.0 Cycles
so we can visually verify every asset against referencia_oficial_usuario.jpg before Three.js integration.
"""
import bpy
import math
import os
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT_DIR = os.path.join(ROOT, "docs", "audit", "v4_blender")
os.makedirs(OUT_DIR, exist_ok=True)


def render_asset_card(rel_path: str, out_name: str, cam_dist_mult=2.2, angle_deg=25):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 16
    scene.cycles.use_denoising = False
    scene.render.resolution_x = 640
    scene.render.resolution_y = 640
    scene.view_settings.view_transform = 'AgX'

    world = bpy.data.worlds.new("W")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.18, 0.16, 0.15, 1.0)
    bg.inputs["Strength"].default_value = 0.85

    sd = bpy.data.lights.new("Sun", type='SUN')
    sd.energy = 3.8
    sd.color = (1.0, 0.82, 0.62)
    so = bpy.data.objects.new("Sun", sd)
    so.rotation_euler = (math.radians(52), 0, math.radians(-35))
    bpy.context.collection.objects.link(so)

    full = os.path.join(ROOT, rel_path)
    bpy.ops.import_scene.gltf(filepath=full)
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    arms = [o for o in bpy.data.objects if o.type == 'ARMATURE']
    tris = sum(len(m.data.polygons) for m in meshes)

    min_v = Vector((1e9, 1e9, 1e9))
    max_v = Vector((-1e9, -1e9, -1e9))
    for m in meshes:
        for corner in m.bound_box:
            wc = m.matrix_world @ Vector(corner)
            min_v.x = min(min_v.x, wc.x); min_v.y = min(min_v.y, wc.y); min_v.z = min(min_v.z, wc.z)
            max_v.x = max(max_v.x, wc.x); max_v.y = max(max_v.y, wc.y); max_v.z = max(max_v.z, wc.z)

    center = (min_v + max_v) * 0.5
    dims = max_v - min_v
    radius = max(dims.x, dims.y, dims.z, 0.1) * 0.5

    cam_d = bpy.data.cameras.new("C")
    cam_d.lens = 45
    cam = bpy.data.objects.new("C", cam_d)
    bpy.context.collection.objects.link(cam)
    ang = math.radians(angle_deg)
    dist = radius * cam_dist_mult * 2.1
    cam.location = center + Vector((math.sin(ang) * dist, -math.cos(ang) * dist, radius * 0.35))
    cam.rotation_euler = (center - cam.location).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam

    out_path = os.path.join(OUT_DIR, out_name)
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    print(f"ASSET: {rel_path} | polys={tris} | arms={len(arms)} | anims={len(bpy.data.actions)} | dims=({dims.x:.2f},{dims.y:.2f},{dims.z:.2f}) -> {out_name}")


if __name__ == "__main__":
    specs = [
        ("assets/hero_v4/warrior_knight.glb", "01_warrior_knight.png", 1.8, 22),
        ("assets/hero_v4/npc_innkeeper.glb", "02_npc_innkeeper.png", 1.8, 20),
        ("assets/hero_v4/tavern_hero.glb", "03_tavern_hero.png", 1.9, 30),
        ("assets/hero_v4/house_hero_1.glb", "04_house_hero_1.png", 1.9, 32),
        ("assets/hero_v4/gatehouse_hero.glb", "05_gatehouse_hero.png", 1.9, 25),
        ("assets/hero_v4/oak_tree.glb", "06_oak_tree.png", 2.0, 25),
    ]
    for rel, out_name, mult, ang in specs:
        render_asset_card(rel, out_name, mult, ang)
