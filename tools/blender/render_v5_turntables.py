"""
Etapa 3 — Renderização Multiângulo Isolada no Blender Cycles (Frente | 3/4 | Costas)
para cada um dos 12 Hero Assets em assets/v5/, gerando pranchas comparativas em docs/audit/v5_isolated/blender/.
"""
import math
import os
import bpy
from mathutils import Vector

ROOT = "/home/antigravity/ordem-do-saber"
V5_DIR = os.path.join(ROOT, "assets", "v5")
OUT_DIR = os.path.join(ROOT, "docs", "audit", "v5_isolated", "blender")
os.makedirs(OUT_DIR, exist_ok=True)

ASSETS = [
    ("01_protagonista_v5.glb", "01_protagonista"),
    ("02_espada_escudo_v5.glb", "02_espada_escudo"),
    ("03_taverneiro_v5.glb", "03_taverneiro"),
    ("04_sentinela_v5.glb", "04_sentinela"),
    ("05_casa_medieval_v5.glb", "05_casa_medieval"),
    ("06_taverna_saber_v5.glb", "06_taverna_saber"),
    ("07_portao_medieval_v5.glb", "07_portao_medieval"),
    ("08_castelo_cidadela_v5.glb", "08_castelo_cidadela"),
    ("09_pinheiro_naturalista_v5.glb", "09_pinheiro_naturalista"),
    ("10_terreno_montanhoso_v5.glb", "10_terreno_montanhoso"),
    ("11_pavimento_paralelepipedos_v5.glb", "11_pavimento_paralelepipedos"),
    ("12_vegetacao_complementar_v5.glb", "12_vegetacao_complementar"),
]


def render_asset_angles(glb_name, tag):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 20
    scene.cycles.use_denoising = False
    scene.render.resolution_x = 560
    scene.render.resolution_y = 480
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"

    # Soft studio sky
    world = bpy.data.worlds.new("Studio")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.14, 0.16, 0.20, 1.0)
    bg.inputs[1].default_value = 0.85

    bpy.ops.import_scene.gltf(filepath=os.path.join(V5_DIR, glb_name))
    meshes = [o for o in scene.objects if o.type == "MESH"]
    mn = Vector((1e9, 1e9, 1e9))
    mx = Vector((-1e9, -1e9, -1e9))
    for o in meshes:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            mn.x, mn.y, mn.z = min(mn.x, w.x), min(mn.y, w.y), min(mn.z, w.z)
            mx.x, mx.y, mx.z = max(mx.x, w.x), max(mx.y, w.y), max(mx.z, w.z)
    center = (mn + mx) * 0.5
    radius = max(0.5, (mx - mn).length * 0.5)

    # 3-point warm golden-hour key + cool rim lighting
    def add_sun(name, rot, energy, color):
        ld = bpy.data.lights.new(name, type="SUN")
        ld.energy = energy
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        lo.rotation_euler = rot
        scene.collection.objects.link(lo)

    add_sun("KeySun", (math.radians(52), 0, math.radians(-35)), 3.2, (1.0, 0.90, 0.76))
    add_sun("RimSun", (math.radians(40), 0, math.radians(145)), 1.4, (0.68, 0.82, 1.0))

    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = 50
    cam_d.clip_end = 1000.0
    cam = bpy.data.objects.new("Cam", cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam

    dist = radius * 2.45
    elev = 0.32 if "terreno" not in tag else 0.65
    angles = [("front", -math.pi * 0.5), ("three_quarter", -math.pi * 0.22), ("back", math.pi * 0.5)]
    for suffix, ang in angles:
        pos = center + Vector((math.cos(ang) * dist, math.sin(ang) * dist, dist * elev))
        cam.location = pos
        direction = (center - pos).normalized()
        cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(OUT_DIR, f"{tag}_{suffix}.png")
        bpy.ops.render.render(write_still=True)
    print(f"  [CYCLES OK] {tag} (front, 3/4, back)", flush=True)


if __name__ == "__main__":
    print("=== RENDERIZANDO VITRINE MULTIÂNGULO BLENDER CYCLES (12 ASSETS) ===", flush=True)
    for glb_name, tag in ASSETS:
        render_asset_angles(glb_name, tag)
    print("=== VITRINE CYCLES CONCLUÍDA ===", flush=True)
