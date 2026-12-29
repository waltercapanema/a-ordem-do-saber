"""
Generates optimized, game-ready medieval pine/fir tree and natural boulder GLBs
using Blender 4.0 (< 300 KB each, replacing the 457 MB un-decimated Poly Haven raw mesh).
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


def make_mat(name, color, roughness=0.85):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    return mat


def build_medieval_tree():
    clear_scene()
    rng = random.Random(42)
    mat_bark = make_mat("MAT_Bark", (0.20, 0.14, 0.09), roughness=0.92)
    mat_leaf1 = make_mat("MAT_FoliageDeep", (0.11, 0.22, 0.09), roughness=0.82)
    mat_leaf2 = make_mat("MAT_FoliageAutumn", (0.24, 0.28, 0.10), roughness=0.80)
    mats = [mat_bark, mat_leaf1, mat_leaf2]

    bm = bmesh.new()
    # Tapered organic trunk with slight curve
    segs = 7
    for i in range(segs):
        t = i / segs
        z0 = t * 5.8
        h = 5.8 / segs + 0.08
        r1 = 0.34 * (1.0 - t * 0.72)
        r2 = 0.34 * (1.0 - (t + 1 / segs) * 0.72)
        cx = math.sin(t * 2.1) * 0.12
        cy = math.cos(t * 1.7) * 0.08
        ret = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=10,
            radius1=r1, radius2=r2, depth=h,
            matrix=Matrix.Translation((cx, cy, z0 + h * 0.5))
        )
        for v in ret["verts"]:
            for f in v.link_faces:
                f.material_index = 0
                f.smooth = True

    # Layered organic foliage boughs (18 irregular subdivided foliage clusters)
    layers = [
        (2.4, 2.2, 6),
        (3.5, 1.85, 6),
        (4.6, 1.45, 5),
        (5.5, 1.0, 4),
        (6.3, 0.55, 1),
    ]
    for lz, rad, count in layers:
        for k in range(count):
            ang = (k / max(1, count)) * math.pi * 2 + lz * 0.7
            dist = rad * 0.55 if count > 1 else 0.0
            bx = math.cos(ang) * dist + rng.uniform(-0.15, 0.15)
            by = math.sin(ang) * dist + rng.uniform(-0.15, 0.15)
            bz = lz + rng.uniform(-0.18, 0.22)
            sc_x = rad * rng.uniform(0.55, 0.78)
            sc_y = rad * rng.uniform(0.55, 0.78)
            sc_z = rad * rng.uniform(0.32, 0.48)
            ret = bmesh.ops.create_icosphere(
                bm, subdivisions=2, radius=1.0,
                matrix=Matrix.Translation((bx, by, bz)) @ Matrix.Diagonal((sc_x, sc_y, sc_z, 1.0))
            )
            m_idx = 1 if (k + int(lz)) % 3 != 0 else 2
            for v in ret["verts"]:
                v.co.x += rng.uniform(-0.08, 0.08)
                v.co.y += rng.uniform(-0.08, 0.08)
                v.co.z += rng.uniform(-0.06, 0.06)
                for f in v.link_faces:
                    f.material_index = m_idx
                    f.smooth = False

    mesh = bpy.data.meshes.new("medieval_tree")
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    obj = bpy.data.objects.new("medieval_tree", mesh)
    bpy.context.collection.objects.link(obj)
    out = os.path.join(OUT_ENV, "medieval_tree.glb")
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True)
    print("EXPORTED TREE:", out, os.path.getsize(out))


def build_boulder():
    clear_scene()
    rng = random.Random(99)
    mat_rock = make_mat("MAT_StoneWall", (0.38, 0.36, 0.34), roughness=0.92)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
    for v in bm.verts:
        n = math.sin(v.co.x * 3.1) * math.cos(v.co.y * 2.7) * 0.22 + rng.uniform(-0.06, 0.06)
        v.co *= (1.0 + n)
        v.co.x *= 1.35
        v.co.y *= 1.05
        v.co.z *= 0.72
        if v.co.z < -0.35:
            v.co.z = -0.35
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, 0.35))
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        f.smooth = True
        for loop in f.loops:
            loop[uv].uv = (loop.vert.co.x * 0.5, loop.vert.co.y * 0.5)

    mesh = bpy.data.meshes.new("medieval_rock")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat_rock)
    obj = bpy.data.objects.new("medieval_rock", mesh)
    bpy.context.collection.objects.link(obj)
    out = os.path.join(OUT_ENV, "medieval_rock.glb")
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True)
    print("EXPORTED ROCK:", out, os.path.getsize(out))


if __name__ == "__main__":
    build_medieval_tree()
    build_boulder()
