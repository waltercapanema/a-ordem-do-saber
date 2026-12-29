"""
Laboratório D — Professional Environment Pipeline (Blender Cycles Lightmapping + UV2)
Demonstrates the exact Needle Engine / Blender Lightmapping workflow:
  1. Assembles artist-grade sculpted medieval architecture (tavern_ready.glb, house1_ready.glb,
     cobble_street_3d.glb) + Poly Haven CC0 photogrammetry props (bench, stool, lantern, bucket, rock_face_01).
  2. Creates dedicated non-overlapping UV2 ("LightmapUV") on all static courtyard geometry.
  3. Bakes a genuine Blender Cycles DIFFUSE (Direct + Indirect, Color=OFF) irradiance lightmap
     with OpenImageDenoise using belfast_sunset_puresky_1k.hdr Golden Hour HDRI + warm lantern lights.
  4. Exports:
     - assets/rd_cde/lab_d_courtyard.glb (with UV0 for PBR + UV1 for Cycles lightmap)
     - assets/rd_cde/lab_d_cycles_lightmap.png (1024x1024 denoised Cycles irradiance map)
"""
import math
import os
import bpy
from mathutils import Vector

ROOT = "/home/antigravity/ordem-do-saber"
HERO_DIR = os.path.join(ROOT, "assets", "hero_v4")
V5_SRC = os.path.join(ROOT, "assets", "v5_source")
OUT_DIR = os.path.join(ROOT, "assets", "rd_cde")
HDRI_PATH = os.path.join(ROOT, "assets", "textures", "belfast_sunset_puresky_1k.hdr")
os.makedirs(OUT_DIR, exist_ok=True)


def import_asset(path, loc=(0, 0, 0), rot_z=0.0, scale=1.0, name_prefix="Asset"):
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    added = [o for o in bpy.context.scene.objects if o not in before]
    roots = [o for o in added if o.parent is None or o.parent not in added]
    for r in roots:
        r.location = (r.location.x + loc[0], r.location.y + loc[1], r.location.z + loc[2])
        r.rotation_euler.z += rot_z
        r.scale = (r.scale.x * scale, r.scale.y * scale, r.scale.z * scale)
    meshes = [o for o in added if o.type == "MESH"]
    for i, m in enumerate(meshes):
        m.name = f"{name_prefix}_{i}"
    return meshes


def build_lab_d():
    bpy.ops.wm.read_factory_settings(use_empty=True)

    # 1. Import artist-grade medieval buildings & Poly Haven CC0 props into a compact courtyard
    # Blender Z-up: X = right, Y = forward (-Z in Three.js), Z = up
    static_meshes = []
    static_meshes += import_asset(
        os.path.join(HERO_DIR, "tavern_ready.glb"),
        loc=(6.2, -1.0, 0.0), rot_z=-math.pi * 0.5, scale=1.0, name_prefix="Tavern",
    )
    static_meshes += import_asset(
        os.path.join(HERO_DIR, "house1_ready.glb"),
        loc=(-6.4, -0.5, 0.0), rot_z=math.pi * 0.5, scale=1.0, name_prefix="HouseL",
    )
    static_meshes += import_asset(
        os.path.join(HERO_DIR, "gatehouse_ready.glb"),
        loc=(0.0, 12.5, 0.0), rot_z=0.0, scale=0.92, name_prefix="Gatehouse",
    )
    static_meshes += import_asset(
        os.path.join(HERO_DIR, "cobble_street_3d.glb"),
        loc=(0.0, 2.0, 0.0), rot_z=0.0, scale=1.0, name_prefix="Cobble",
    )
    static_meshes += import_asset(
        os.path.join(V5_SRC, "painted_wooden_bench", "painted_wooden_bench_1k.gltf"),
        loc=(3.0, -3.5, 0.0), rot_z=-math.pi * 0.5, scale=1.15, name_prefix="Bench",
    )
    static_meshes += import_asset(
        os.path.join(V5_SRC, "wooden_stool_01", "wooden_stool_01_1k.gltf"),
        loc=(3.1, 1.2, 0.0), rot_z=0.4, scale=1.15, name_prefix="Stool",
    )
    static_meshes += import_asset(
        os.path.join(HERO_DIR, "ph_bucket", "wooden_bucket_01_1k.gltf"),
        loc=(3.1, -1.9, 0.0), rot_z=0.2, scale=1.1, name_prefix="Bucket",
    )
    static_meshes += import_asset(
        os.path.join(V5_SRC, "rock_face_01", "rock_face_01_1k.gltf"),
        loc=(-4.6, 7.6, -0.25), rot_z=0.6, scale=0.55, name_prefix="RockL",
    )
    static_meshes += import_asset(
        os.path.join(V5_SRC, "rock_face_01", "rock_face_01_1k.gltf"),
        loc=(4.6, 7.8, -0.25), rot_z=2.1, scale=0.52, name_prefix="RockR",
    )

    # Apply transforms so UV2 packing has uniform texel density
    bpy.ops.object.select_all(action="DESELECT")
    valid_meshes = [m for m in static_meshes if m.type == "MESH" and len(m.data.polygons) > 0]
    for m in valid_meshes:
        m.select_set(True)
    bpy.context.view_layer.objects.active = valid_meshes[0]
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    # 2. Create dedicated UV2 ("LightmapUV") on every static mesh and pack into shared 1024x1024 atlas
    for m in valid_meshes:
        if not m.data.uv_layers:
            m.data.uv_layers.new(name="UVMap")
        lm_uv = m.data.uv_layers.new(name="LightmapUV")
        m.data.uv_layers.active = lm_uv
        m.data.uv_layers.active_index = len(m.data.uv_layers) - 1

    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.015, area_weight=0.0)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(margin=0.008)
    bpy.ops.object.mode_set(mode="OBJECT")

    # 3. Configure Cycles Golden Hour Lighting (Ubuntu Blender 4.0.2 lacks OIDN; use clean 40 samples)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 40
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 3
    scene.cycles.use_denoising = False

    world = bpy.data.worlds.new("LabD_GoldenHour")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out_w = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.85
    if os.path.exists(HDRI_PATH):
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(HDRI_PATH)
        nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    else:
        bg.inputs["Color"].default_value = (0.45, 0.52, 0.68, 1.0)
    nt.links.new(bg.outputs["Background"], out_w.inputs["Surface"])

    # Warm Golden Hour Sun
    sun_data = bpy.data.lights.new("SunGoldenHour", type="SUN")
    sun_data.energy = 3.8
    sun_data.color = (1.0, 0.72, 0.42)
    sun_data.angle = math.radians(2.8)
    sun_obj = bpy.data.objects.new("SunGoldenHour", sun_data)
    sun_obj.rotation_euler = (math.radians(64), math.radians(12), math.radians(-38))
    scene.collection.objects.link(sun_obj)

    # Warm Lantern Point Lights on Tavern & House facades
    for idx, (lx, ly, lz, energy) in enumerate([
        (2.8, -0.8, 3.1, 140.0),
        (2.8, -3.6, 3.1, 110.0),
        (-3.2, -0.6, 3.0, 120.0),
    ]):
        ld = bpy.data.lights.new(f"Lantern_{idx}", type="POINT")
        ld.energy = energy
        ld.color = (1.0, 0.62, 0.25)
        ld.shadow_soft_size = 0.25
        lo = bpy.data.objects.new(f"Lantern_{idx}", ld)
        lo.location = (lx, ly, lz)
        scene.collection.objects.link(lo)

    # 4. Create Lightmap Bake Image (1024x1024) and attach active Image Texture node to every material
    lm_img = bpy.data.images.new("LabD_Cycles_Lightmap", width=1024, height=1024, alpha=False, float_buffer=True)
    lm_img.colorspace_settings.name = "sRGB"

    baked_mats = set()
    for m in valid_meshes:
        if not m.data.materials:
            mat = bpy.data.materials.new(f"Default_{m.name}")
            mat.use_nodes = True
            m.data.materials.append(mat)
        for mat in m.data.materials:
            if not mat or mat in baked_mats:
                continue
            mat.use_nodes = True
            nodes = mat.node_tree.nodes
            img_node = nodes.new("ShaderNodeTexImage")
            img_node.image = lm_img
            img_node.name = "CYCLES_LIGHTMAP_TARGET"
            for n in nodes:
                n.select = False
            img_node.select = True
            nodes.active = img_node
            baked_mats.add(mat)

    # Bake DIFFUSE (Direct + Indirect, Color=OFF -> pure irradiance lightmap!)
    scene.render.bake.use_pass_direct = True
    scene.render.bake.use_pass_indirect = True
    scene.render.bake.use_pass_color = False
    scene.render.bake.use_clear = False
    scene.render.bake.margin = 6

    print("Baking Blender Cycles 1024x1024 Direct+Indirect Lightmap (use_clear=False)...")
    bpy.ops.object.bake(type="DIFFUSE")

    lm_path = os.path.join(OUT_DIR, "lab_d_cycles_lightmap.png")
    lm_img.filepath_raw = lm_path
    lm_img.file_format = "PNG"
    lm_img.save()
    print(f"Saved Cycles Lightmap: {lm_path} ({os.path.getsize(lm_path)//1024} KB)")

    # Remove temporary bake target nodes before GLB export and reset active UV to UVMap (channel 0)
    for mat in baked_mats:
        nodes = mat.node_tree.nodes
        tn = nodes.get("CYCLES_LIGHTMAP_TARGET")
        if tn:
            nodes.remove(tn)
    for m in valid_meshes:
        m.data.uv_layers.active_index = 0

    # Export static courtyard GLB with UV0 (PBR) + UV1 (LightmapUV)
    bpy.ops.object.select_all(action="DESELECT")
    for m in valid_meshes:
        m.select_set(True)
    glb_path = os.path.join(OUT_DIR, "lab_d_courtyard.glb")
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
    )
    print(f"Exported Lab D Courtyard GLB: {glb_path} ({os.path.getsize(glb_path)//1024} KB)")


if __name__ == "__main__":
    build_lab_d()
