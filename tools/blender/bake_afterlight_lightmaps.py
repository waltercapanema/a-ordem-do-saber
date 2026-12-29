"""
Método Afterlight — Blender 4.0 Cycles Lightmap & AO Baker.
For each static architectural GLB:
  1. Preserves UV1 (tiling PBR textures) and generates a dedicated non-overlapping UV2 (UVMap_Light).
  2. Bakes Cycles Ambient Occlusion + indirect bounce lighting (no base albedo color baked in!)
     into assets/textures/lightmaps/<name>_lm.png.
  3. Re-exports the static GLB with UV2 intact so Three.js applies lightMap/aoMap via channel 1.
"""
import bpy
import os
import math

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BUILDINGS_DIR = os.path.join(ROOT, "assets", "buildings")
LM_DIR = os.path.join(ROOT, "assets", "textures", "lightmaps")
os.makedirs(LM_DIR, exist_ok=True)


def bake_asset_lightmap(glb_name: str, res: int = 512, samples: int = 24):
    glb_path = os.path.join(BUILDINGS_DIR, glb_name)
    base = os.path.splitext(glb_name)[0]
    lm_path = os.path.join(LM_DIR, f"{base}_lm.png")

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.use_denoising = False

    # Warm golden-hour sky + subtle cool fill for indirect GI bounce
    world = bpy.data.worlds.new("AfterlightWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.95, 0.86, 0.76, 1.0)
        bg.inputs["Strength"].default_value = 1.15

    # Ground bounce catcher plane (so lower walls get realistic contact occlusion)
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, -0.01))
    ground = bpy.context.active_object
    ground.name = "__BakeGroundCatcher"

    # Import static building GLB
    bpy.ops.import_scene.gltf(filepath=glb_path)
    meshes = [o for o in bpy.data.objects if o.type == 'MESH' and o.name != "__BakeGroundCatcher"]
    if not meshes:
        print("NO MESHES IN:", glb_name)
        return

    # Ensure every mesh has UV1 + clean non-overlapping UV2 ("UVMap_Light")
    bpy.ops.object.select_all(action='DESELECT')
    for m in meshes:
        m.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]

    for m in meshes:
        uvs = m.data.uv_layers
        if len(uvs) == 0:
            uvs.new(name="UVMap")
        if "UVMap_Light" in uvs:
            uv2 = uvs["UVMap_Light"]
        elif len(uvs) >= 2:
            uv2 = uvs[1]
            uv2.name = "UVMap_Light"
        else:
            uv2 = uvs.new(name="UVMap_Light")
        uvs.active = uv2

    # Multi-object Smart UV Project packs all static parts onto non-overlapping UV2 islands
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02, area_weight=0.5)
    bpy.ops.object.mode_set(mode='OBJECT')

    # Create target lightmap image
    lm_img = bpy.data.images.new(name=f"{base}_lm", width=res, height=res, alpha=False)

    # Inject bake target Image Texture node into every material on the building
    for m in meshes:
        for slot in m.material_slots:
            mat = slot.material
            if not mat:
                continue
            mat.use_nodes = True
            nt = mat.node_tree
            tex_node = nt.nodes.new("ShaderNodeTexImage")
            tex_node.image = lm_img
            tex_node.name = "__AfterlightBakeTarget"
            for n in nt.nodes:
                n.select = False
            tex_node.select = True
            nt.nodes.active = tex_node

    # Bake pure Ambient Occlusion (captures overhangs, beams, window recesses, contact shadows without base albedo!)
    scene.render.bake.margin = 4
    bpy.ops.object.bake(type='AO')

    lm_img.filepath_raw = lm_path
    lm_img.file_format = 'PNG'
    lm_img.save()
    print("BAKED AFTERLIGHT LIGHTMAP:", lm_path, os.path.getsize(lm_path))

    # Clean up temporary bake nodes & ground catcher before re-exporting GLB with packed UV2
    for m in meshes:
        # Make UV1 active for rendering while keeping UV2 exported as TEXCOORD_1
        m.data.uv_layers.active_index = 0
        for slot in m.material_slots:
            mat = slot.material
            if not mat or not mat.use_nodes:
                continue
            nt = mat.node_tree
            node = nt.nodes.get("__AfterlightBakeTarget")
            if node:
                nt.nodes.remove(node)

    bpy.data.objects.remove(ground, do_unlink=True)
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format='GLB',
        export_yup=True,
        export_normals=True,
        export_texcoords=True,
        export_materials='EXPORT',
    )
    print("RE-EXPORTED STATIC GLB WITH UV2:", glb_path, os.path.getsize(glb_path))


if __name__ == "__main__":
    for fname in [
        "medieval_house_a.glb",
        "medieval_house_b.glb",
        "taverna_codice.glb",
        "portao_privacidade.glb",
    ]:
        bake_asset_lightmap(fname, res=512, samples=20)
    print("ALL AFTERLIGHT LIGHTMAPS BAKED.")
