"""
Renders real 3D preview screenshots directly from the project's actual .glb models,
Poly Haven CC0 props, PBR textures, and sunset HDRI using Blender 4.0 Cycles (CPU).
Outputs to docs/screenshots/:
  - 01_vila_iniciacao_3d.png
  - 02_taverna_interior_3d.png
  - 03_guerreiro_espadas_3d.png
"""
import bpy
import math
import os
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT_DIR = os.path.join(ROOT, "docs", "screenshots")
os.makedirs(OUT_DIR, exist_ok=True)


def setup_scene(samples=24, res_x=1280, res_y=720):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.use_denoising = False
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.exposure = 0.25

    # Load actual Poly Haven sunset HDRI
    world = bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    bg = nt.nodes.new("ShaderNodeBackground")
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    out = nt.nodes.new("ShaderNodeOutputWorld")
    hdri_path = os.path.join(ROOT, "assets", "textures", "hdri_sunset.hdr")
    if os.path.exists(hdri_path):
        env.image = bpy.data.images.load(hdri_path)
    bg.inputs["Strength"].default_value = 0.85
    nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    return scene


def import_gltf(rel_path, loc=(0, 0, 0), rot_deg=(0, 0, 0), scale=1.0):
    full = os.path.join(ROOT, rel_path)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=full)
    added = [o for o in bpy.data.objects if o not in before]
    roots = [o for o in added if o.parent is None]
    parent = bpy.data.objects.new(os.path.basename(rel_path), None)
    bpy.context.collection.objects.link(parent)
    for r in roots:
        r.parent = parent
    parent.location = loc
    parent.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    parent.scale = (scale, scale, scale)
    return parent, added


def apply_pbr_tex(mat, alias, repeat=1.0):
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if not bsdf:
        return
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (repeat, repeat, repeat)
    nt.links.new(tex_coord.outputs["UV"], mapping.inputs["Vector"])

    diff_p = os.path.join(ROOT, "assets", "textures", f"{alias}_diff.jpg")
    nor_p = os.path.join(ROOT, "assets", "textures", f"{alias}_nor.jpg")
    rough_p = os.path.join(ROOT, "assets", "textures", f"{alias}_rough.jpg")

    if os.path.exists(diff_p):
        img = nt.nodes.new("ShaderNodeTexImage")
        img.image = bpy.data.images.load(diff_p)
        nt.links.new(mapping.outputs["Vector"], img.inputs["Vector"])
        nt.links.new(img.outputs["Color"], bsdf.inputs["Base Color"])
    if os.path.exists(rough_p):
        img = nt.nodes.new("ShaderNodeTexImage")
        img.image = bpy.data.images.load(rough_p)
        img.image.colorspace_settings.name = 'Non-Color'
        nt.links.new(mapping.outputs["Vector"], img.inputs["Vector"])
        nt.links.new(img.outputs["Color"], bsdf.inputs["Roughness"])
    if os.path.exists(nor_p):
        img = nt.nodes.new("ShaderNodeTexImage")
        img.image = bpy.data.images.load(nor_p)
        img.image.colorspace_settings.name = 'Non-Color'
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(mapping.outputs["Vector"], img.inputs["Vector"])
        nt.links.new(img.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])


def upgrade_scene_materials():
    for mat in bpy.data.materials:
        n = mat.name
        if n.startswith("MAT_StoneWall"):
            apply_pbr_tex(mat, "stone_wall", 1.5)
        elif n.startswith("MAT_Plaster"):
            apply_pbr_tex(mat, "plaster", 1.2)
        elif n.startswith("MAT_AgedWood"):
            apply_pbr_tex(mat, "wood_planks", 1.5)
        elif n.startswith("MAT_RoofTiles"):
            apply_pbr_tex(mat, "roof_tiles", 1.6)
        elif n.startswith("MAT_ArmorSteel"):
            apply_pbr_tex(mat, "metal", 2.0)


def add_camera(loc, target, lens=36):
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.lens = lens
    cam_obj = bpy.data.objects.new("Cam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    cam_obj.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.camera = cam_obj
    return cam_obj


def add_point_light(loc, energy, color=(1.0, 0.72, 0.36)):
    ld = bpy.data.lights.new("Pt", type='POINT')
    ld.energy = energy
    ld.color = color
    lo = bpy.data.objects.new("Pt", ld)
    lo.location = loc
    bpy.context.collection.objects.link(lo)


def render_village():
    scene = setup_scene(samples=20)
    # Warm sunset sun
    sd = bpy.data.lights.new("Sun", type='SUN')
    sd.energy = 4.2
    sd.color = (1.0, 0.72, 0.42)
    so = bpy.data.objects.new("Sun", sd)
    so.rotation_euler = (math.radians(68), math.radians(15), math.radians(-38))
    bpy.context.collection.objects.link(so)

    # Cobblestone ground + reflective puddle
    bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 0, 0))
    ground = bpy.context.active_object
    gmat = bpy.data.materials.new("CobbleGround")
    apply_pbr_tex(gmat, "cobblestone", 14.0)
    ground.data.materials.append(gmat)

    bpy.ops.mesh.primitive_circle_add(radius=2.6, fill_type='NGON', location=(-1.2, 6.0, 0.02))
    puddle = bpy.context.active_object
    puddle.scale = (1.3, 0.85, 1.0)
    pmat = bpy.data.materials.new("Puddle")
    pmat.use_nodes = True
    bsdf = pmat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.08, 0.10, 0.13, 1)
    bsdf.inputs["Roughness"].default_value = 0.03
    bsdf.inputs["Metallic"].default_value = 0.92
    puddle.data.materials.append(pmat)

    # Note: Blender Z-up vs Three.js Y-up: GLTF import brings Y-up into Blender Z-up automatically!
    # Our Blender world coordinates here: street along +Y (north = +Y)
    import_gltf("assets/buildings/taverna_codice.glb", loc=(-12.0, 6.0, 0), rot_deg=(0, 0, -90))
    import_gltf("assets/buildings/medieval_house_a.glb", loc=(11.5, 4.0, 0), rot_deg=(0, 0, 90))
    import_gltf("assets/buildings/medieval_house_b.glb", loc=(11.8, 16.0, 0), rot_deg=(0, 0, 92))
    import_gltf("assets/buildings/medieval_house_a.glb", loc=(-11.8, 19.0, 0), rot_deg=(0, 0, -88))
    import_gltf("assets/buildings/portao_privacidade.glb", loc=(0, 27.0, 0), rot_deg=(0, 0, 180))

    # Warrior + Enemy + Poly Haven props
    import_gltf("assets/characters/guerreiro_ordem.glb", loc=(0.0, 0.0, 0), rot_deg=(0, 0, 15))
    import_gltf("assets/weapons/espada_conhecimento.glb", loc=(0.45, 0.35, 0.95), rot_deg=(75, 0, -25))
    import_gltf("assets/weapons/escudo_iniciacao.glb", loc=(-0.48, 0.25, 1.05), rot_deg=(0, 0, 35))
    import_gltf("assets/characters/sentinela_inimigo.glb", loc=(2.6, 13.0, 0), rot_deg=(0, 0, 195))

    import_gltf("assets/environments/barrel/wine_barrel_01_1k.gltf", loc=(-7.2, 3.2, 0), scale=1.1)
    import_gltf("assets/environments/crate/wooden_crate_01_1k.gltf", loc=(7.0, 5.2, 0), rot_deg=(0, 0, 22))
    import_gltf("assets/environments/lantern/Lantern_01_1k.gltf", loc=(-6.5, 6.2, 2.6), scale=1.2)
    import_gltf("assets/environments/medieval_tree.glb", loc=(-13.5, 32.0, 0), scale=1.4)
    import_gltf("assets/environments/medieval_tree.glb", loc=(13.0, 31.0, 0), scale=1.5)
    import_gltf("assets/environments/medieval_tree.glb", loc=(0.0, 38.0, 0), scale=1.6)
    import_gltf("assets/environments/medieval_rock.glb", loc=(-8.5, 25.0, 0), scale=1.0)

    add_point_light((-6.5, 6.2, 2.7), 220)
    add_point_light((6.5, 10.0, 2.8), 180)
    add_point_light((0.0, 25.2, 3.0), 160, (0.024, 0.7, 0.7))

    upgrade_scene_materials()
    add_camera((1.6, -5.2, 2.45), (-0.6, 10.0, 1.9), lens=32)
    scene.render.filepath = os.path.join(OUT_DIR, "01_vila_iniciacao_3d.png")
    bpy.ops.render.render(write_still=True)
    print("RENDERED:", scene.render.filepath)


def render_tavern():
    scene = setup_scene(samples=24)
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.08

    # Floor & Walls
    bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, 0))
    fl = bpy.context.active_object
    m_fl = bpy.data.materials.new("TavFloor")
    apply_pbr_tex(m_fl, "cobblestone", 4.0)
    fl.data.materials.append(m_fl)

    m_st = bpy.data.materials.new("TavStone")
    apply_pbr_tex(m_st, "stone_wall", 3.0)
    for loc, rot in [((0, 5.2, 2.4), (90, 0, 0)), ((-5.5, 0, 2.4), (90, 0, 90)), ((5.5, 0, 2.4), (90, 0, -90))]:
        bpy.ops.mesh.primitive_plane_add(size=11, location=loc, rotation=tuple(math.radians(a) for a in rot))
        bpy.context.active_object.data.materials.append(m_st)

    # Bar counter
    m_wd = bpy.data.materials.new("TavWood")
    apply_pbr_tex(m_wd, "wood_planks", 2.0)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 1.5, 0.56))
    c = bpy.context.active_object
    c.scale = (5.4, 0.9, 1.12)
    c.data.materials.append(m_wd)

    # Poly Haven furniture & Mestre Aldric
    import_gltf("assets/characters/mestre_aldric.glb", loc=(0, 2.75, 0), rot_deg=(0, 0, 180))
    import_gltf("assets/buildings/bookshelf/wooden_bookshelf_worn_1k.gltf", loc=(-3.2, 4.5, 0), rot_deg=(0, 0, 180), scale=1.25)
    import_gltf("assets/buildings/bookshelf/wooden_bookshelf_worn_1k.gltf", loc=(3.2, 4.5, 0), rot_deg=(0, 0, 180), scale=1.25)
    import_gltf("assets/buildings/tavern_table/WoodenTable_01_1k.gltf", loc=(-2.8, -1.5, 0), scale=1.1)
    import_gltf("assets/buildings/books/book_encyclopedia_set_01_1k.gltf", loc=(1.1, 1.4, 1.15), scale=1.3)
    import_gltf("assets/buildings/candleholders/brass_candleholders_1k.gltf", loc=(-1.2, 1.4, 1.15), scale=1.3)
    import_gltf("assets/buildings/chandelier/lantern_chandelier_01_1k.gltf", loc=(0, 0.2, 3.2), scale=1.35)
    import_gltf("assets/environments/barrel/wine_barrel_01_1k.gltf", loc=(4.2, 3.2, 0), scale=1.1)

    add_point_light((0, 0.2, 2.8), 260, (1.0, 0.72, 0.35))
    add_point_light((-1.2, 1.4, 1.7), 90, (1.0, 0.78, 0.42))
    add_point_light((-4.4, 1.0, 1.2), 280, (1.0, 0.48, 0.16))
    add_point_light((0.5, 1.8, 2.2), 110, (1.0, 0.85, 0.65))

    upgrade_scene_materials()
    add_camera((1.9, -2.5, 1.95), (-0.2, 2.6, 1.45), lens=32)
    scene.render.filepath = os.path.join(OUT_DIR, "02_taverna_interior_3d.png")
    bpy.ops.render.render(write_still=True)
    print("RENDERED:", scene.render.filepath)


def render_warrior_closeup():
    scene = setup_scene(samples=24)
    sd = bpy.data.lights.new("Sun", type='SUN')
    sd.energy = 4.0
    sd.color = (1.0, 0.74, 0.46)
    so = bpy.data.objects.new("Sun", sd)
    so.rotation_euler = (math.radians(60), math.radians(10), math.radians(-30))
    bpy.context.collection.objects.link(so)

    bpy.ops.mesh.primitive_plane_add(size=24, location=(0, 0, 0))
    fl = bpy.context.active_object
    m_fl = bpy.data.materials.new("CobbleClose")
    apply_pbr_tex(m_fl, "cobblestone", 6.0)
    fl.data.materials.append(m_fl)

    import_gltf("assets/characters/guerreiro_ordem.glb", loc=(0, 0, 0), rot_deg=(0, 0, 165))
    import_gltf("assets/weapons/espada_conhecimento.glb", loc=(-0.55, -0.22, 0.92), rot_deg=(80, 0, 15))
    import_gltf("assets/weapons/escudo_iniciacao.glb", loc=(0.50, -0.18, 1.05), rot_deg=(0, 0, 155))
    import_gltf("assets/weapons/espada_iniciacao.glb", loc=(-1.35, -0.35, 0.85), rot_deg=(0, 0, 0))

    add_point_light((-0.8, -1.5, 1.8), 110, (0.024, 0.7, 0.7))
    add_point_light((1.5, -1.8, 2.2), 140, (1.0, 0.82, 0.58))

    upgrade_scene_materials()
    add_camera((-0.45, -3.1, 1.45), (-0.25, 0.0, 1.05), lens=44)
    scene.render.filepath = os.path.join(OUT_DIR, "03_guerreiro_espadas_3d.png")
    bpy.ops.render.render(write_still=True)
    print("RENDERED:", scene.render.filepath)


if __name__ == "__main__":
    render_village()
    render_tavern()
    render_warrior_closeup()
    print("ALL 3D PREVIEWS RENDERED.")
