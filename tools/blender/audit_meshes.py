"""
Protocol Section 3 — Automated Blender 4.0 Mesh & Geometry Audit.
Inspects every .glb in assets/ for:
  - Physical dimensions (X, Y, Z in meters)
  - Triangle & vertex counts
  - Material slots
  - UV1 and UV2 (lightmap) presence
  - Non-manifold / open boundary edges & degenerate faces
Outputs JSON report to docs/audit/mesh_audit.json.
"""
import bpy
import bmesh
import json
import os
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ASSETS_DIR = os.path.join(ROOT, "assets")
OUT_JSON = os.path.join(ROOT, "docs", "audit", "mesh_audit.json")
os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)


def audit_glb(filepath: str):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=filepath)

    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    armatures = [o for o in bpy.data.objects if o.type == 'ARMATURE']
    actions = [a.name for a in bpy.data.actions]

    total_tris = 0
    total_verts = 0
    degenerate_faces = 0
    non_manifold_edges = 0
    has_uv1 = False
    has_uv2 = False
    mat_names = set()

    min_v = Vector((1e9, 1e9, 1e9))
    max_v = Vector((-1e9, -1e9, -1e9))

    for obj in meshes:
        mesh = obj.data
        if len(mesh.uv_layers) >= 1:
            has_uv1 = True
        if len(mesh.uv_layers) >= 2:
            has_uv2 = True
        for slot in obj.material_slots:
            if slot.material:
                mat_names.add(slot.material.name)

        bm = bmesh.new()
        bm.from_mesh(mesh)
        bm.transform(obj.matrix_world)
        total_verts += len(bm.verts)
        for v in bm.verts:
            min_v.x = min(min_v.x, v.co.x)
            min_v.y = min(min_v.y, v.co.y)
            min_v.z = min(min_v.z, v.co.z)
            max_v.x = max(max_v.x, v.co.x)
            max_v.y = max(max_v.y, v.co.y)
            max_v.z = max(max_v.z, v.co.z)

        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        total_tris += len(bm.faces)
        for f in bm.faces:
            if f.calc_area() < 1e-7:
                degenerate_faces += 1
        for e in bm.edges:
            if not e.is_manifold:
                non_manifold_edges += 1
        bm.free()

    dims = (max_v - min_v) if total_verts > 0 else Vector((0, 0, 0))
    return {
        "file": os.path.relpath(filepath, ROOT),
        "sizeKB": round(os.path.getsize(filepath) / 1024.0, 1),
        "meshObjects": len(meshes),
        "armatures": len(armatures),
        "animations": len(actions),
        "triangles": total_tris,
        "vertices": total_verts,
        "dimensionsMeters": {
            "x": round(dims.x, 2),
            "y": round(dims.y, 2),
            "z": round(dims.z, 2),
        },
        "materials": sorted(list(mat_names)),
        "hasUV1": has_uv1,
        "hasUV2": has_uv2,
        "degenerateFaces": degenerate_faces,
        "nonManifoldEdges": non_manifold_edges,
    }


def main():
    results = []
    for dirpath, _, filenames in os.walk(ASSETS_DIR):
        for fn in sorted(filenames):
            if fn.endswith(".glb"):
                results.append(audit_glb(os.path.join(dirpath, fn)))

    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print(f"MESH AUDIT SAVED ({len(results)} GLBs) -> {OUT_JSON}")
    for r in results:
        print(
            f"  {r['file']}: {r['triangles']} tris | dims={r['dimensionsMeters']} | "
            f"UV1={r['hasUV1']} UV2={r['hasUV2']} | anims={r['animations']} | nonManifold={r['nonManifoldEdges']}"
        )


if __name__ == "__main__":
    main()
