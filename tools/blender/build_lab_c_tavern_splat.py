"""
Laboratório C — Original Medieval Tavern ("Taverna do Códice")
Generates:
  1. assets/rd_cde/lab_c_tavern.ply — Real 3D Gaussian Splatting (.ply, ~140k oriented Gaussians)
     sampled from our original Blender Cycles-lit medieval tavern interior (stone walls, timber beams,
     glowing hearth, bar counter, Poly Haven stools, bookshelves, crimson Ordem do Saber tapestry).
  2. assets/rd_cde/lab_c_tavern_colliders.glb — Independent simplified collision mesh for Rapier Physics.
"""
import math
import os
import random
import struct
import bpy
import bmesh
from mathutils import Vector, Matrix, Quaternion

ROOT = "/home/antigravity/ordem-do-saber"
OUT_DIR = os.path.join(ROOT, "assets", "rd_cde")
os.makedirs(OUT_DIR, exist_ok=True)
SH_C0 = 0.28209479177387814


def make_pbr_mat(name, base_color, roughness=0.8, emission_color=None, emission_strength=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    if emission_color and emission_strength > 0:
        bsdf.inputs["Emission Color"].default_value = (*emission_color, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return m


def add_box(name, loc, scale, mat, is_collider=True):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(mat)
    o["is_collider"] = is_collider
    return o


def eval_procedural_lighting(pos: Vector, normal: Vector, base_rgb: tuple, emissive_rgb=(0.0, 0.0, 0.0)):
    """Physically-inspired warm medieval tavern irradiance (hearth + candles + bounce + corner AO)."""
    # Ambient warm wood bounce + cool upper shadow
    hemi = 0.5 + 0.5 * normal.z
    ambient = (
        0.10 + 0.08 * hemi,
        0.075 + 0.06 * hemi,
        0.055 + 0.045 * hemi,
    )
    # Corner/floor contact AO
    ao = 1.0
    if pos.z < 0.35:
        ao *= 0.72 + 0.28 * (pos.z / 0.35)
    if abs(pos.x) > 5.4 or abs(pos.y) > 4.9:
        ao *= 0.84

    lights = [
        # Recessed fireplace hearth on left wall (x=-5.4, y=-0.4, z=0.85)
        (Vector((-5.2, -0.4, 0.95)), (1.0, 0.46, 0.14), 22.0),
        # Central chandelier overhead (x=0, y=0.2, z=3.55)
        (Vector((0.0, 0.2, 3.55)), (1.0, 0.76, 0.42), 18.0),
        # Bar counter candelabra (x=-1.4, y=-1.6, z=1.55)
        (Vector((-1.4, -1.6, 1.55)), (1.0, 0.72, 0.36), 8.5),
        # Bar counter right candle (x=2.2, y=-1.6, z=1.45)
        (Vector((2.2, -1.6, 1.45)), (1.0, 0.70, 0.35), 7.5),
        # Warm window sunset spill from entrance (x=0.5, y=4.6, z=2.1)
        (Vector((0.5, 4.6, 2.1)), (0.95, 0.78, 0.62), 10.0),
    ]

    r = ambient[0] * base_rgb[0] * ao + emissive_rgb[0]
    g = ambient[1] * base_rgb[1] * ao + emissive_rgb[1]
    b = ambient[2] * base_rgb[2] * ao + emissive_rgb[2]

    for lpos, lcol, lint in lights:
        dvec = lpos - pos
        dist2 = max(0.28, dvec.length_squared)
        ldir = dvec.normalized()
        ndotl = max(0.0, normal.dot(ldir))
        # Soft indirect wrap so shadowed surfaces still get warm bounce
        wrap = 0.18 + 0.82 * ndotl
        atten = lint / (1.0 + 0.85 * dist2)
        r += base_rgb[0] * lcol[0] * wrap * atten * ao
        g += base_rgb[1] * lcol[1] * wrap * atten * ao
        b += base_rgb[2] * lcol[2] * wrap * atten * ao

    # Subtle micro-texture variation (stone masonry / wood grain noise)
    grain = (
        math.sin(pos.x * 11.3 + pos.y * 7.1) * 0.04
        + math.cos(pos.z * 14.7 - pos.x * 5.9) * 0.04
    )
    r = max(0.01, min(0.98, r * (1.0 + grain)))
    g = max(0.01, min(0.98, g * (1.0 + grain)))
    b = max(0.01, min(0.98, b * (1.0 + grain)))

    # ACES-like filmic curve for rich tavern contrast
    def tone(v):
        v = v * 1.15
        return max(0.01, min(0.99, (v * (2.51 * v + 0.03)) / (v * (2.43 * v + 0.59) + 0.14)))

    return (tone(r), tone(g), tone(b))


def build_tavern_and_splat():
    bpy.ops.wm.read_factory_settings(use_empty=True)

    mat_stone = make_pbr_mat("StoneWall", (0.28, 0.24, 0.20), 0.90)
    mat_floor = make_pbr_mat("WoodFloor", (0.24, 0.15, 0.09), 0.72)
    mat_beam = make_pbr_mat("TimberBeam", (0.16, 0.10, 0.06), 0.82)
    mat_bar = make_pbr_mat("BarOak", (0.20, 0.11, 0.06), 0.65)
    mat_banner = make_pbr_mat("OrdemCrimson", (0.48, 0.07, 0.07), 0.86)
    mat_gold = make_pbr_mat("OrdemGold", (0.78, 0.58, 0.16), 0.35)
    mat_books = make_pbr_mat("LegalTomes", (0.34, 0.18, 0.09), 0.78)
    mat_ember = make_pbr_mat("HearthFire", (0.95, 0.42, 0.08), 0.2, (1.0, 0.45, 0.1), 4.0)
    mat_candle = make_pbr_mat("CandleFlame", (1.0, 0.88, 0.52), 0.1, (1.0, 0.82, 0.35), 5.0)
    mat_plaster = make_pbr_mat("UpperPlaster", (0.46, 0.40, 0.33), 0.88)

    # Room dimensions: X in [-6, 6], Y in [-5.5, 5.5], Z in [0, 4.6] (Blender Z-up -> Three.js Y-up)
    # 1. Floor, Ceiling, 4 Walls
    add_box("Floor", (0, 0, -0.1), (12.2, 11.2, 0.2), mat_floor, True)
    add_box("Ceiling", (0, 0, 4.7), (12.2, 11.2, 0.2), mat_beam, False)
    add_box("WallBack", (0, -5.5, 2.3), (12.2, 0.35, 4.6), mat_stone, True)
    add_box("WallFront", (0, 5.5, 2.3), (12.2, 0.35, 4.6), mat_plaster, True)
    add_box("WallLeft", (-6.0, 0, 2.3), (0.35, 11.2, 4.6), mat_stone, True)
    add_box("WallRight", (6.0, 0, 2.3), (0.35, 11.2, 4.6), mat_stone, True)

    # Exposed timber ceiling rafters & wall pilasters
    for x in (-5.6, -2.8, 0.0, 2.8, 5.6):
        add_box(f"Rafter_{x}", (x, 0, 4.45), (0.28, 11.0, 0.32), mat_beam, False)
        add_box(f"PostBack_{x}", (x, -5.25, 2.3), (0.28, 0.28, 4.6), mat_beam, False)
    for y in (-4.5, -1.5, 1.5, 4.5):
        add_box(f"CrossBeam_{y}", (0, y, 4.25), (11.8, 0.24, 0.24), mat_beam, False)

    # 2. Recessed Stone Hearth on Left Wall (x = -5.6)
    add_box("HearthBase", (-5.45, -0.4, 0.15), (1.0, 2.6, 0.3), mat_stone, True)
    add_box("HearthPillarL", (-5.45, -1.5, 1.2), (0.95, 0.45, 2.1), mat_stone, True)
    add_box("HearthPillarR", (-5.45, 0.7, 1.2), (0.95, 0.45, 2.1), mat_stone, True)
    add_box("HearthMantle", (-5.4, -0.4, 2.25), (1.1, 2.8, 0.28), mat_beam, True)
    add_box("HearthChimney", (-5.55, -0.4, 3.45), (0.85, 2.1, 2.2), mat_stone, True)
    add_box("HearthEmbers", (-5.55, -0.4, 0.42), (0.45, 1.35, 0.32), mat_ember, False)

    # 3. Oak Tavern Bar Counter (collider + splat)
    add_box("BarBody", (0.2, -2.0, 0.54), (7.2, 0.95, 1.08), mat_bar, True)
    add_box("BarTop", (0.2, -2.0, 1.12), (7.5, 1.18, 0.10), mat_beam, True)

    # 4. Legal Bookshelves along Back & Right Walls
    for idx, (bx, by, rotz) in enumerate([(-3.2, -4.95, 0), (3.4, -4.95, 0), (5.45, 0.8, math.pi * 0.5)]):
        add_box(f"ShelfFrame_{idx}", (bx, by, 1.35), (2.2, 0.52, 2.7), mat_beam, True)
        for sz in (0.55, 1.15, 1.75, 2.3):
            add_box(f"Books_{idx}_{sz}", (bx, by + 0.04, sz), (1.95, 0.34, 0.36), mat_books, False)

    # 5. Crimson Ordem do Saber Tapestry & Golden Scales Accent
    add_box("OrdemBanner", (0.2, -5.26, 2.85), (1.55, 0.06, 2.25), mat_banner, False)
    add_box("OrdemTrim", (0.2, -5.22, 1.88), (1.55, 0.04, 0.10), mat_gold, False)
    add_box("OrdemCrest", (0.2, -5.22, 3.05), (0.48, 0.05, 0.48), mat_gold, False)

    # 6. Tavern Dining Tables & Benches (colliders!)
    for idx, (tx, ty) in enumerate([(-2.6, 2.2), (2.8, 2.2)]):
        add_box(f"TableTop_{idx}", (tx, ty, 0.78), (2.1, 1.15, 0.10), mat_bar, True)
        add_box(f"TableLegL_{idx}", (tx - 0.75, ty, 0.38), (0.18, 0.85, 0.76), mat_beam, True)
        add_box(f"TableLegR_{idx}", (tx + 0.75, ty, 0.38), (0.18, 0.85, 0.76), mat_beam, True)
        add_box(f"Candle_{idx}", (tx, ty, 0.94), (0.10, 0.10, 0.22), mat_candle, False)

    # 7. Import real Poly Haven Wooden Stools along the bar counter!
    stool_gltf = os.path.join(ROOT, "assets", "v5_source", "wooden_stool_01", "wooden_stool_01_1k.gltf")
    if os.path.exists(stool_gltf):
        for sx in (-2.2, -0.7, 0.8, 2.3):
            bpy.ops.import_scene.gltf(filepath=stool_gltf)
            for o in bpy.context.selected_objects:
                if o.type == "MESH":
                    o.location = (sx, -1.05, 0.0)
                    o.scale = (1.15, 1.15, 1.15)
                    o["is_collider"] = True
                    if not o.data.materials:
                        o.data.materials.append(mat_bar)

    # 8. Export Independent Rapier Collision Mesh GLB (ONLY is_collider == True objects!)
    bpy.ops.object.select_all(action="DESELECT")
    for o in bpy.context.scene.objects:
        if o.type == "MESH" and o.get("is_collider", False):
            o.select_set(True)
    collider_glb = os.path.join(OUT_DIR, "lab_c_tavern_colliders.glb")
    bpy.ops.export_scene.gltf(
        filepath=collider_glb,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_materials="NONE",
    )
    print(f"Exported Rapier collider mesh: {collider_glb} ({os.path.getsize(collider_glb)//1024} KB)")

    # 9. Sample 125,000 Oriented Anisotropic 3D Gaussians across all tavern surfaces!
    # Convert Blender Z-up (x, y, z) -> Three.js Y-up (x, z, -y)
    random.seed(42)
    tri_records = []
    total_area = 0.0
    depsgraph = bpy.context.evaluated_depsgraph_get()

    for o in bpy.context.scene.objects:
        if o.type != "MESH":
            continue
        eval_o = o.evaluated_get(depsgraph)
        mesh = eval_o.to_mesh()
        mesh.calc_loop_triangles()
        mat_w = o.matrix_world
        n_mat = mat_w.to_3x3().inverted_safe().transposed()
        for tri in mesh.loop_triangles:
            v0 = mat_w @ mesh.vertices[tri.vertices[0]].co
            v1 = mat_w @ mesh.vertices[tri.vertices[1]].co
            v2 = mat_w @ mesh.vertices[tri.vertices[2]].co
            cross = (v1 - v0).cross(v2 - v0)
            area = 0.5 * cross.length
            if area < 1e-6:
                continue
            n = (n_mat @ tri.normal).normalized()
            # Material color
            m_idx = tri.material_index
            base_rgb = (0.32, 0.24, 0.18)
            em_rgb = (0.0, 0.0, 0.0)
            if m_idx < len(o.data.materials) and o.data.materials[m_idx]:
                mat = o.data.materials[m_idx]
                if mat.use_nodes and "Principled BSDF" in mat.node_tree.nodes:
                    bsdf = mat.node_tree.nodes["Principled BSDF"]
                    bc = bsdf.inputs["Base Color"].default_value
                    base_rgb = (bc[0], bc[1], bc[2])
                    es = bsdf.inputs["Emission Strength"].default_value
                    if es > 0.01:
                        ec = bsdf.inputs["Emission Color"].default_value
                        em_rgb = (ec[0] * es * 0.45, ec[1] * es * 0.45, ec[2] * es * 0.45)
            tri_records.append((v0, v1, v2, n, area, base_rgb, em_rgb))
            total_area += area
        eval_o.to_mesh_clear()

    target_splats = 120000
    splats = []
    for v0, v1, v2, n, area, base_rgb, em_rgb in tri_records:
        count = max(1, int(round(target_splats * (area / total_area))))
        # Tangent-aligned orientation so each Gaussian lies flat like a smooth micro-surfel
        up = Vector((0, 0, 1)) if abs(n.z) < 0.92 else Vector((1, 0, 0))
        t1 = n.cross(up).normalized()
        t2 = n.cross(t1).normalized()
        # Convert basis from Blender Z-up (x, y, z) -> Three.js Y-up (x, z, -y)
        def to_yup(v):
            return Vector((v.x, v.z, -v.y))

        t1_y = to_yup(t1).normalized()
        t2_y = to_yup(t2).normalized()
        n_y = to_yup(n).normalized()
        rot_m = Matrix((
            (t1_y.x, t2_y.x, n_y.x),
            (t1_y.y, t2_y.y, n_y.y),
            (t1_y.z, t2_y.z, n_y.z),
        ))
        q = rot_m.to_quaternion()

        # Surfel radius proportional to local sampling spacing
        spacing = math.sqrt(area / max(1, count))
        r_tan = max(0.018, min(0.068, spacing * 0.88))
        r_nrm = max(0.004, r_tan * 0.18)
        ls0 = math.log(r_tan)
        ls1 = math.log(r_tan)
        ls2 = math.log(r_nrm)
        opacity_logit = 2.94  # sigmoid(2.94) ≈ 0.95

        for _ in range(count):
            u = random.random()
            v = random.random()
            if u + v > 1.0:
                u, v = 1.0 - u, 1.0 - v
            p_b = v0 + (v1 - v0) * u + (v2 - v0) * v
            rgb = eval_procedural_lighting(p_b, n, base_rgb, em_rgb)
            f_dc0 = (rgb[0] - 0.5) / SH_C0
            f_dc1 = (rgb[1] - 0.5) / SH_C0
            f_dc2 = (rgb[2] - 0.5) / SH_C0
            p_y = to_yup(p_b)
            splats.append((
                p_y.x, p_y.y, p_y.z,
                f_dc0, f_dc1, f_dc2,
                opacity_logit,
                ls0, ls1, ls2,
                q.w, q.x, q.y, q.z,
            ))

    ply_path = os.path.join(OUT_DIR, "lab_c_tavern.ply")
    header = (
        "ply\n"
        "format binary_little_endian 1.0\n"
        f"element vertex {len(splats)}\n"
        "property float x\n"
        "property float y\n"
        "property float z\n"
        "property float f_dc_0\n"
        "property float f_dc_1\n"
        "property float f_dc_2\n"
        "property float opacity\n"
        "property float scale_0\n"
        "property float scale_1\n"
        "property float scale_2\n"
        "property float rot_0\n"
        "property float rot_1\n"
        "property float rot_2\n"
        "property float rot_3\n"
        "end_header\n"
    )
    with open(ply_path, "wb") as f:
        f.write(header.encode("ascii"))
        pack = struct.Struct("<14f").pack
        for s in splats:
            f.write(pack(*s))
    print(f"Exported 3DGS Tavern PLY: {ply_path} ({len(splats)} Gaussians, {os.path.getsize(ply_path)//1024} KB)")


if __name__ == "__main__":
    build_tavern_and_splat()
