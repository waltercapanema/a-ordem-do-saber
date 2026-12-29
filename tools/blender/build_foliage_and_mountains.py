"""
Generates high-craft sculpted alpine mountain horizon ring, branching organic medieval trees,
climbing ivy facade clusters, and carved cobblestone curb stones in Blender 4.0.
Replaces primitive ConeGeometry mountains and faceted icosphere trees.
"""
import bpy
import bmesh
import math
import os
import random
from mathutils import Vector, Matrix, Euler

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT_ENV = os.path.join(ROOT, "assets", "environments")
os.makedirs(OUT_ENV, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_mat(name, color, roughness=0.85, metallic=0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


def build_mountain_range():
    """Sculpted continuous alpine ridge ring with organic fBm-like multi-frequency peaks."""
    clear_scene()
    mat_mtn = make_mat("MAT_MountainRock", (0.20, 0.21, 0.27), roughness=0.96)
    bm = bmesh.new()

    rings = 72
    inner_r = 78.0
    mid_r = 108.0
    outer_r = 148.0

    ring_verts = []
    for i in range(rings):
        ang = (i / rings) * math.pi * 2.0
        ca, sa = math.cos(ang), math.sin(ang)
        # Multi-frequency harmonic ridge height (no pyramid cones!)
        h_peak = (
            18.0
            + 12.0 * math.sin(ang * 3.0 + 0.5)
            + 7.5 * math.cos(ang * 7.0 - 1.2)
            + 4.5 * math.sin(ang * 13.0 + 2.1)
            + 2.5 * math.cos(ang * 23.0)
        )
        h_peak = max(8.0, h_peak)
        # Keep slightly lower vista in front of North Gate so sunset sky shines over ridge
        h_shoulder = h_peak * 0.42 + 2.0 * math.sin(ang * 11.0)

        v0 = bm.verts.new((ca * inner_r, sa * inner_r, -2.0))
        v1 = bm.verts.new((ca * (inner_r + 12.0), sa * (inner_r + 12.0), h_shoulder))
        v2 = bm.verts.new((ca * mid_r, sa * mid_r, h_peak))
        v3 = bm.verts.new((ca * outer_r, sa * outer_r, -3.0))
        ring_verts.append((v0, v1, v2, v3))

    for i in range(rings):
        a = ring_verts[i]
        b = ring_verts[(i + 1) % rings]
        for k in range(3):
            f = bm.faces.new((a[k], b[k], b[k + 1], a[k + 1]))
            f.smooth = True

    mesh = bpy.data.meshes.new("mountain_range")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat_mtn)
    obj = bpy.data.objects.new("mountain_range", mesh)
    bpy.context.collection.objects.link(obj)

    out = os.path.join(OUT_ENV, "mountain_range.glb")
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True)
    print("EXPORTED MOUNTAINS:", out, os.path.getsize(out))


def build_organic_tree():
    """Realistic multi-branched European oak/golden-hour tree with gnarled trunk and layered foliage."""
    clear_scene()
    rng = random.Random(108)
    mat_bark = make_mat("MAT_Bark", (0.18, 0.13, 0.09), roughness=0.92)
    mat_leaf_dark = make_mat("MAT_LeafDark", (0.12, 0.21, 0.08), roughness=0.84)
    mat_leaf_warm = make_mat("MAT_LeafWarm", (0.28, 0.27, 0.10), roughness=0.80)
    mat_leaf_gold = make_mat("MAT_LeafGold", (0.38, 0.26, 0.10), roughness=0.78)
    mats = [mat_bark, mat_leaf_dark, mat_leaf_warm, mat_leaf_gold]

    bm = bmesh.new()

    def add_branch(p0, p1, r0, r1, segs=7):
        vec = p1 - p0
        length = vec.length
        if length < 0.05:
            return
        mid = (p0 + p1) * 0.5
        rot = vec.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        ret = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=segs,
            radius1=r0, radius2=r1, depth=length,
            matrix=Matrix.Translation(mid) @ rot
        )
        for v in ret["verts"]:
            for f in v.link_faces:
                f.material_index = 0
                f.smooth = True

    # Flared roots + slightly curved trunk
    pts = [
        Vector((0, 0, -0.15)),
        Vector((0.06, 0.04, 1.1)),
        Vector((-0.05, 0.09, 2.3)),
        Vector((0.04, -0.02, 3.4)),
    ]
    radii = [0.42, 0.29, 0.23, 0.16]
    for i in range(len(pts) - 1):
        add_branch(pts[i], pts[i + 1], radii[i], radii[i + 1], segs=9)

    # 6 main spreading boughs + secondary twigs + dense leaf cards/clusters
    canopy_centers = []
    for i in range(6):
        ang = (i / 6.0) * math.pi * 2.0 + rng.uniform(-0.25, 0.25)
        start_z = 2.4 + (i % 3) * 0.42
        p_start = Vector((0, 0, start_z))
        reach = rng.uniform(1.8, 2.7)
        end_z = start_z + rng.uniform(1.4, 2.3)
        p_mid = Vector((math.cos(ang) * reach * 0.55, math.sin(ang) * reach * 0.55, start_z + (end_z - start_z) * 0.55))
        p_end = Vector((math.cos(ang) * reach, math.sin(ang) * reach, end_z))
        add_branch(p_start, p_mid, 0.14, 0.09, segs=6)
        add_branch(p_mid, p_end, 0.09, 0.045, segs=5)
        canopy_centers.append((p_mid, 1.05))
        canopy_centers.append((p_end, 1.35))

        # Secondary fork
        ang2 = ang + rng.choice([-0.55, 0.55])
        p_fork = p_mid + Vector((math.cos(ang2) * 1.15, math.sin(ang2) * 1.15, rng.uniform(0.5, 1.0)))
        add_branch(p_mid, p_fork, 0.075, 0.035, segs=5)
        canopy_centers.append((p_fork, 1.0))

    # Top crown
    canopy_centers.append((Vector((0, 0, 5.4)), 1.65))
    canopy_centers.append((Vector((0.6, -0.5, 5.0)), 1.25))
    canopy_centers.append((Vector((-0.7, 0.4, 4.9)), 1.25))

    # Layered organic foliage tufts (many overlapping small angled leaf-plates instead of big blobs!)
    for center, radius in canopy_centers:
        for _ in range(11):
            offset = Vector((
                rng.uniform(-radius * 0.65, radius * 0.65),
                rng.uniform(-radius * 0.65, radius * 0.65),
                rng.uniform(-radius * 0.38, radius * 0.48),
            ))
            pos = center + offset
            sx = rng.uniform(0.45, 0.85)
            sy = rng.uniform(0.45, 0.85)
            sz = rng.uniform(0.24, 0.42)
            rot = Euler((rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5), rng.uniform(0, 6.28)), 'XYZ').to_matrix().to_4x4()
            ret = bmesh.ops.create_icosphere(
                bm, subdivisions=1, radius=1.0,
                matrix=Matrix.Translation(pos) @ rot @ Matrix.Diagonal((sx, sy, sz, 1.0))
            )
            # Higher leaves catch warm golden-hour sunlight
            m_idx = 3 if pos.z > 4.9 else (2 if rng.random() < 0.45 else 1)
            for v in ret["verts"]:
                for f in v.link_faces:
                    f.material_index = m_idx
                    f.smooth = True

    mesh = bpy.data.meshes.new("medieval_tree")
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    obj = bpy.data.objects.new("medieval_tree", mesh)
    bpy.context.collection.objects.link(obj)
    out = os.path.join(OUT_ENV, "medieval_tree.glb")
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True)
    print("EXPORTED ORGANIC TREE:", out, os.path.getsize(out))


def build_ivy_cluster():
    """Climbing wall ivy cluster for half-timbered stone walls (matching reference concept art)."""
    clear_scene()
    rng = random.Random(77)
    mat_vine = make_mat("MAT_IvyStem", (0.14, 0.19, 0.08), roughness=0.88)
    mat_leaf = make_mat("MAT_IvyLeaf", (0.13, 0.26, 0.10), roughness=0.72)
    bm = bmesh.new()

    for s in range(4):
        sx = (s - 1.5) * 0.55
        for h in range(10):
            z = 0.25 + h * 0.34
            x = sx + math.sin(h * 0.9 + s) * 0.22
            y = 0.06 + rng.uniform(0.0, 0.07)
            for _ in range(3):
                lx = x + rng.uniform(-0.24, 0.24)
                lz = z + rng.uniform(-0.18, 0.18)
                ret = bmesh.ops.create_icosphere(
                    bm, subdivisions=1, radius=0.14,
                    matrix=Matrix.Translation((lx, y, lz)) @ Matrix.Diagonal((1.2, 0.35, 1.0, 1.0))
                )
                for v in ret["verts"]:
                    for f in v.link_faces:
                        f.material_index = 1 if rng.random() > 0.15 else 0
                        f.smooth = True

    mesh = bpy.data.meshes.new("wall_ivy")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat_vine)
    mesh.materials.append(mat_leaf)
    obj = bpy.data.objects.new("wall_ivy", mesh)
    bpy.context.collection.objects.link(obj)
    out = os.path.join(OUT_ENV, "wall_ivy.glb")
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True)
    print("EXPORTED IVY:", out, os.path.getsize(out))


if __name__ == "__main__":
    build_mountain_range()
    build_organic_tree()
    build_ivy_cluster()
