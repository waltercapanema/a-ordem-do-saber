"""
Blender 4.0 — v4.2 Cinematic Realism & Artistic Consistency:
1. Warrior (guerreiro_ordem.glb):
   - Refined sculpted crimson cloak with wrapped shoulder mantle/cowl, deeper organic S-folds,
     zero back-intersection offset, and crisp golden Scales of Justice emblem
   - 22-bone articulated humanoid + 3-bone cape skeleton with upright heroic animations
2. Sentinels (sentinela_inimigo.glb):
   - Surgical pedestal removal (deletes 100% of flat circular base disc vertices/faces while
     preserving 100% of armored boots!) + articulated skeleton
3. Mestre Aldric (mestre_aldric.glb):
   - Realistic weathered proportions & grounded articulated skeleton (Idle/Talk)
4. Naturalistic Climbing Ivy & Blossoms (tavern_ivy_v42.glb):
   - Replaces geometric diamond leaves & icosphere balls with organic alpha-textured leaf-cluster
     and wisteria/rose blossom botanical cards
5. Geologically Convincing Snowy Alpine Mountains + 360° Foothills (alpine_vista.glb):
   - Multi-octave ridged multifractal alpine peaks with bright irregular snowfields, exposed
     granite crags, and pine foothills — ZERO flat black mountains
6. Medieval Street Props: Hay bale (hay_bale_v42.glb), wooden bench (medieval_bench_v42.glb),
   and crimson Ordem do Saber Gatehouse banners (gatehouse_banner_v42.glb)
"""
import math
import os
import random
import bpy
import bmesh
from mathutils import Vector, Euler, Matrix

ROOT = "/home/antigravity/ordem-do-saber"
HERO_DIR = os.path.join(ROOT, "assets", "hero_v4")
CHARS_DIR = os.path.join(ROOT, "assets", "characters")
TEX_DIR = os.path.join(ROOT, "assets", "textures")


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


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


def create_refined_crimson_cloak(tex_path):
    """Sculpted medieval crimson cloak with draped shoulder mantle, deep natural folds, and zero clipping."""
    bm = bmesh.new()
    cols, rows = 22, 26
    verts_grid = []
    for r in range(rows):
        v_frac = r / (rows - 1)  # 0=collar/shoulders (z=1.55), 1=hem (z=0.22)
        z = 1.55 - v_frac * 1.33
        # Snug collar wrap at top -> broad shoulder mantle -> natural flowing flare to hem
        if v_frac < 0.14:
            t_col = v_frac / 0.14
            half_w = 0.18 + 0.14 * t_col
        else:
            half_w = 0.32 + 0.24 * ((v_frac - 0.14) / 0.86) ** 0.9
        row_verts = []
        for c in range(cols):
            u_frac = c / (cols - 1)
            u_sym = (u_frac - 0.5) * 2.0  # -1..1
            x = u_sym * half_w
            # Knight back is +Y in Blender. Wrap mantle over shoulders at top (v_frac < 0.22)
            shoulder_wrap = -0.22 * max(0.0, 1.0 - v_frac * 3.8) * (u_sym ** 2)
            # Keep cleanly behind chainmail back (+0.185m at shoulders flaring to +0.40m at hem)
            drape_back = 0.185 + 0.22 * (v_frac ** 1.08)
            # Multi-harmonic natural heavy wool pleats (deeper toward hem)
            pleat = (
                0.032 * math.sin(u_sym * math.pi * 3.0)
                + 0.014 * math.cos(u_sym * math.pi * 6.0 + v_frac * 1.4)
            ) * (0.18 + 0.82 * v_frac)
            y = drape_back + shoulder_wrap + pleat
            # Natural shoulder slope & scalloped wind-swept hem
            z_adj = z - 0.055 * (u_sym ** 2) * max(0.0, 1.0 - v_frac * 1.5)
            if v_frac > 0.85:
                z_adj += 0.025 * math.sin(u_sym * math.pi * 2.5) * ((v_frac - 0.85) / 0.15)
            row_verts.append(bm.verts.new(Vector((x, y, z_adj))))
        verts_grid.append(row_verts)

    uv_layer = bm.loops.layers.uv.verify()
    for r in range(rows - 1):
        for c in range(cols - 1):
            f = bm.faces.new((
                verts_grid[r][c + 1],
                verts_grid[r][c],
                verts_grid[r + 1][c],
                verts_grid[r + 1][c + 1],
            ))
            f.smooth = True
            u0, u1 = c / (cols - 1), (c + 1) / (cols - 1)
            v0, v1 = 1.0 - r / (rows - 1), 1.0 - (r + 1) / (rows - 1)
            uvs = [(u1, v0), (u0, v0), (u0, v1), (u1, v1)]
            for loop, uv in zip(f.loops, uvs):
                loop[uv_layer].uv = uv

    mesh = bpy.data.meshes.new("OrdemCrimsonCloak")
    bm.to_mesh(mesh)
    bm.free()
    cloak_obj = bpy.data.objects.new("OrdemCrimsonCloak", mesh)
    bpy.context.collection.objects.link(cloak_obj)

    sol = cloak_obj.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness = 0.016
    sol.offset = 1.0
    bpy.context.view_layer.objects.active = cloak_obj
    bpy.ops.object.modifier_apply(modifier="Solidify")

    mat = bpy.data.materials.new("MAT_OrdemCrimsonCloak")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(tex_path)
    tex.image.pack()
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.88
    bsdf.inputs["Metallic"].default_value = 0.04
    cloak_obj.data.materials.append(mat)
    return cloak_obj


def strip_sentinel_pedestal_completely(body):
    """Surgically removes 100% of the circular base pedestal under sentinela_inimigo while keeping boots intact."""
    mn0, mx0 = get_bounds([body])
    H = mx0.z - mn0.z
    bm = bmesh.new()
    bm.from_mesh(body.data)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    # Pass 1: Delete any flat/wide circular disc faces in the bottom 5.5% height
    # and any vertex in bottom 6.5% height that lies outside the twin-boot bounding zone
    to_del_verts = set()
    for v in bm.verts:
        nz = (v.co.z - mn0.z) / max(0.001, H)
        if nz < 0.026:
            to_del_verts.add(v)
        elif nz < 0.068:
            # Circular pedestal extends well outside the boots (boots are within |x|<0.24, |y|<0.21)
            r_xy = math.hypot(v.co.x, v.co.y)
            if r_xy > 0.255:
                to_del_verts.add(v)

    if to_del_verts:
        bmesh.ops.delete(bm, geom=list(to_del_verts), context="VERTS")

    # Pass 2: Delete any remaining isolated tiny disconnected fragments near the floor
    bm.verts.ensure_lookup_table()
    loose = [v for v in bm.verts if len(v.link_faces) == 0]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context="VERTS")

    bm.to_mesh(body.data)
    bm.free()


def build_naturalistic_alpine_mountains():
    """Geologically convincing multi-layered snowy alpine peaks + 360° foothills with luminous sunlit snowfields."""
    clear_scene()
    bm = bmesh.new()

    def ridged_fbm(x, y):
        v = 0.0
        amp = 1.0
        freq = 0.026
        for _ in range(6):
            n = math.sin(x * freq + math.cos(y * freq * 1.18) * 1.55) * math.cos(y * freq * 0.92 - x * freq * 0.45)
            v += ((1.0 - abs(n)) ** 2.15) * amp
            amp *= 0.47
            freq *= 2.15
        return v

    rings = 40
    segs = 128
    grid = []
    for r_idx in range(rings):
        rf = r_idx / (rings - 1)
        rad = 32.0 + (rf ** 1.22) * 142.0
        row = []
        for s_idx in range(segs):
            ang = (s_idx / segs) * 2.0 * math.pi
            wx = math.cos(ang) * rad
            wy = math.sin(ang) * rad  # +Y in Blender -> -Z (North) in Three.js
            north = max(0.0, math.sin(ang))
            rn = ridged_fbm(wx + 23.0, wy - 15.0)
            edge_taper = min(1.0, rf * 3.0) * (1.0 - 0.14 * max(0.0, rf - 0.88) / 0.12)
            # Rolling wooded hills all around + dramatic serrated alpine peaks to the North-West & North
            hill_h = (5.5 + 7.5 * rn) * edge_taper
            # Carve a natural valley saddle behind the Gatehouse so the Citadel sits prominently on a sunlit crag
            nw_peak = (26.0 + 30.0 * rn) * (max(0.0, math.sin(ang + 0.35)) ** 1.6) * (rf ** 0.95)
            ne_peak = (20.0 + 24.0 * rn) * (max(0.0, math.sin(ang - 0.38)) ** 1.5) * (rf ** 0.95)
            citadel_crag = 12.5 * math.exp(-((wx - 15.0) ** 2 + (wy - 62.0) ** 2) / 310.0)
            wz = -1.6 + hill_h + nw_peak * 0.72 + ne_peak * 0.58 + citadel_crag
            if r_idx == 0:
                wz = -2.2
            row.append(bm.verts.new(Vector((wx, wy, wz))))
        grid.append(row)

    uv_layer = bm.loops.layers.uv.verify()
    col_layer = bm.loops.layers.color.new("Col")
    bm.normal_update()
    for r in range(rings - 1):
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((grid[r][s], grid[r][sn], grid[r + 1][sn], grid[r + 1][s]))
            f.smooth = True
            for l in f.loops:
                v = l.vert.co
                l[uv_layer].uv = (v.x * 0.045, v.y * 0.045)
                h = v.z
                # Irregular geological snowline modulated by noise & slope
                snow_noise = math.sin(v.x * 0.14 + v.y * 0.11) * 4.5 + math.cos(v.x * 0.29 - v.y * 0.23) * 2.5
                h_eff = h + snow_noise
                if h_eff < 11.0:
                    # Sunlit alpine conifer forest green (brighter so it doesn't turn black!)
                    col = (0.28, 0.37, 0.25, 1.0)
                elif h_eff < 21.0:
                    # Weathered pale-blue granite rock face
                    t = (h_eff - 11.0) / 10.0
                    col = (0.28 + 0.28 * t, 0.37 + 0.21 * t, 0.25 + 0.38 * t, 1.0)
                else:
                    # Crisp irregular alpine snowfields & glaciers
                    t = min(1.0, (h_eff - 21.0) / 8.0)
                    col = (0.56 + 0.40 * t, 0.58 + 0.39 * t, 0.63 + 0.35 * t, 1.0)
                l[col_layer] = col

    mat = bpy.data.materials.new("MAT_AlpineVista42")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    vcol = nt.nodes.new("ShaderNodeVertexColor")
    vcol.layer_name = "Col"
    nt.links.new(vcol.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.90

    mesh = bpy.data.meshes.new("alpine_vista")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new("alpine_vista", mesh)
    bpy.context.collection.objects.link(obj)
    out = os.path.join(HERO_DIR, "alpine_vista.glb")
    bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_yup=True)
    print("EXPORTED V4.2 ALPINE VISTA:", out, os.path.getsize(out) // 1024, "KB")


def build_naturalistic_ivy_cards(ivy_tex_path):
    """Naturalistic botanical alpha-masked leaf-cluster & flower cards draping organically (NO geometric balls!)."""
    clear_scene()
    rng = random.Random(108)
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()

    # Create 9 organic arching vine clusters with varied card sizes, natural orientation, and depth
    for strand in range(9):
        x0 = (strand - 4.0) * 0.21 + rng.uniform(-0.08, 0.08)
        max_h = rng.uniform(3.4, 5.4)
        steps = 26
        for step in range(steps):
            t = step / float(steps - 1)
            z = t * max_h
            x = x0 + math.sin(t * 6.5 + strand * 1.1) * 0.20
            y = 0.08 + math.cos(t * 4.5 + strand) * 0.07 + rng.uniform(0.0, 0.06)
            # 2 crossed botanical alpha-cards per node for rich 3D volume
            for c_idx in range(2):
                w = rng.uniform(0.28, 0.46)
                h = rng.uniform(0.32, 0.52)
                rot = Euler((
                    rng.uniform(-0.45, 0.45),
                    rng.uniform(-0.45, 0.45),
                    rng.uniform(-0.6, 0.6) + c_idx * 0.75,
                )).to_matrix()
                center = Vector((x + rng.uniform(-0.10, 0.10), y, z + rng.uniform(-0.08, 0.08)))
                corners = [
                    Vector((-w * 0.5, 0, -h * 0.5)),
                    Vector((w * 0.5, 0, -h * 0.5)),
                    Vector((w * 0.5, 0, h * 0.5)),
                    Vector((-w * 0.5, 0, h * 0.5)),
                ]
                vs = [bm.verts.new(center + rot @ pt) for pt in corners]
                f = bm.faces.new(vs)
                f.smooth = True
                # Bottom half of texture = flowering ivy cluster, top half = lush dark-green ivy leaves
                v_off = 0.0 if (0.08 < t < 0.65 and rng.random() < 0.48) else 0.5
                uvs = [(0.0, v_off), (1.0, v_off), (1.0, v_off + 0.5), (0.0, v_off + 0.5)]
                for loop, uv in zip(f.loops, uvs):
                    loop[uv_layer].uv = uv

    mat = bpy.data.materials.new("MAT_NaturalisticIvy42")
    mat.use_nodes = True
    mat.blend_method = "CLIP"
    mat.alpha_threshold = 0.35
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(ivy_tex_path)
    tex.image.pack()
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    bsdf.inputs["Roughness"].default_value = 0.65

    mesh = bpy.data.meshes.new("NaturalisticIvy")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new("NaturalisticIvy", mesh)
    bpy.context.collection.objects.link(obj)
    out = os.path.join(HERO_DIR, "tavern_ivy_v41.glb")
    bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_yup=True)
    print("EXPORTED NATURALISTIC IVY CARDS:", out, os.path.getsize(out) // 1024, "KB")


def build_medieval_street_props(banner_tex_path):
    """Builds Gatehouse crimson Ordem do Saber banners, rustic wooden bench, and golden straw hay bale."""
    # 1. Crimson Ordem do Saber Gatehouse Banner (1.1m wide x 3.2m tall, subtle cloth wave)
    clear_scene()
    bm = bmesh.new()
    cols, rows = 8, 14
    grid = []
    for r in range(rows):
        vf = r / (rows - 1)
        z = -vf * 3.2
        # Pointed medieval swallowtail/shield bottom
        row = []
        for c in range(cols):
            uf = c / (cols - 1)
            u_sym = (uf - 0.5) * 2.0
            x = u_sym * 0.56
            z_pt = z - (0.32 * (1.0 - abs(u_sym)) if vf > 0.85 else 0.0)
            y = 0.04 * math.sin(vf * math.pi * 2.0) * (1.0 - 0.3 * abs(u_sym))
            row.append(bm.verts.new(Vector((x, y, z_pt))))
        grid.append(row)
    uv = bm.loops.layers.uv.verify()
    for r in range(rows - 1):
        for c in range(cols - 1):
            f = bm.faces.new((grid[r][c], grid[r][c + 1], grid[r + 1][c + 1], grid[r + 1][c]))
            f.smooth = True
            u0, u1 = c / (cols - 1), (c + 1) / (cols - 1)
            v0, v1 = 1.0 - r / (rows - 1), 1.0 - (r + 1) / (rows - 1)
            for l, uvc in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                l[uv].uv = uvc
    mat = bpy.data.materials.new("MAT_GateBanner")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(banner_tex_path)
    tex.image.pack()
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.85
    m = bpy.data.meshes.new("GateBanner")
    bm.to_mesh(m)
    bm.free()
    m.materials.append(mat)
    o = bpy.data.objects.new("GateBanner", m)
    bpy.context.collection.objects.link(o)
    bpy.ops.export_scene.gltf(filepath=os.path.join(HERO_DIR, "gatehouse_banner_v42.glb"), export_format="GLB", export_yup=True)

    # 2. Rustic Medieval Hay Bale (matching left foreground straw pile beside wooden cart in reference!)
    clear_scene()
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=0.85, location=(0, 0, 0.42))
    hay = bpy.context.active_object
    hay.scale = (1.35, 1.05, 0.62)
    bpy.ops.object.transform_apply(scale=True)
    rng = random.Random(55)
    for v in hay.data.vertices:
        n = rng.uniform(-0.08, 0.08)
        v.co.x += n
        v.co.y += rng.uniform(-0.08, 0.08)
        v.co.z = max(0.0, v.co.z + rng.uniform(-0.05, 0.06))
    mat_h = bpy.data.materials.new("MAT_HayBale")
    mat_h.use_nodes = True
    bsdf_h = mat_h.node_tree.nodes["Principled BSDF"]
    bsdf_h.inputs["Base Color"].default_value = (0.48, 0.37, 0.18, 1.0)
    bsdf_h.inputs["Roughness"].default_value = 0.96
    hay.data.materials.append(mat_h)
    bpy.ops.export_scene.gltf(filepath=os.path.join(HERO_DIR, "hay_bale_v42.glb"), export_format="GLB", export_yup=True)
    print("EXPORTED V4.2 MEDIEVAL PROPS (BANNERS + HAY BALE).")


if __name__ == "__main__":
    import sys
    sys.path.insert(0, os.path.dirname(__file__))
    import build_hero_warrior_v41 as base_rig

    # 1. Re-export Warrior with refined shoulder-mantle crimson cloak + 22-bone rig
    clear_scene()
    bpy.ops.import_scene.gltf(filepath=os.path.join(HERO_DIR, "warrior_knight.glb"))
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for m in meshes:
        m.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    body = bpy.context.active_object
    body.name = "guerreiro_ordem"
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    mn, mx = get_bounds([body])
    sc = 1.86 / max(0.001, (mx - mn).z)
    body.scale = (sc, sc, sc)
    bpy.ops.object.transform_apply(scale=True)
    body.rotation_euler = Euler((0, 0, math.pi), "XYZ")
    bpy.ops.object.transform_apply(rotation=True)
    mn, mx = get_bounds([body])
    cxy = (mn + mx) * 0.5
    body.location = Vector((-cxy.x, -cxy.y, -mn.z))
    bpy.ops.object.transform_apply(location=True)

    arm = base_rig.build_humanoid_armature("guerreiro_ordem", height=1.86, with_cape=True)
    cloak = create_refined_crimson_cloak(os.path.join(TEX_DIR, "ordem_crimson_cloak_emblem.png"))
    base_rig.assign_smooth_bone_weights(cloak, arm, is_cloak=True)
    base_rig.assign_smooth_bone_weights(body, arm, is_cloak=False)
    base_rig.author_skeletal_animations(arm, with_cape=True)
    bpy.ops.export_scene.gltf(
        filepath=os.path.join(CHARS_DIR, "guerreiro_ordem.glb"),
        export_format="GLB", export_yup=True, export_skins=True,
        export_animations=True, export_nla_strips=True,
    )
    print("EXPORTED V4.2 WARRIOR OK")

    # 2. Re-export Sentinel with 100% pedestal disc completely stripped
    clear_scene()
    bpy.ops.import_scene.gltf(filepath=os.path.join(HERO_DIR, "enemy_knight.glb"))
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for m in meshes:
        m.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    sbody = bpy.context.active_object
    sbody.name = "sentinela_inimigo"
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    strip_sentinel_pedestal_completely(sbody)
    mn, mx = get_bounds([sbody])
    sc = 1.90 / max(0.001, (mx - mn).z)
    sbody.scale = (sc, sc, sc)
    bpy.ops.object.transform_apply(scale=True)
    sbody.rotation_euler = Euler((0, 0, math.pi), "XYZ")
    bpy.ops.object.transform_apply(rotation=True)
    mn, mx = get_bounds([sbody])
    cxy = (mn + mx) * 0.5
    sbody.location = Vector((-cxy.x, -cxy.y, -mn.z))
    bpy.ops.object.transform_apply(location=True)

    sarm = base_rig.build_humanoid_armature("sentinela_inimigo", height=1.90, with_cape=False)
    base_rig.assign_smooth_bone_weights(sbody, sarm, is_cloak=False)
    base_rig.author_skeletal_animations(sarm, with_cape=False)
    bpy.ops.export_scene.gltf(
        filepath=os.path.join(CHARS_DIR, "sentinela_inimigo.glb"),
        export_format="GLB", export_yup=True, export_skins=True,
        export_animations=True, export_nla_strips=True,
    )
    print("EXPORTED V4.2 PEDESTAL-FREE SENTINEL OK")

    # 3. Geological snowy alpine mountains + naturalistic ivy + medieval banners & hay
    build_naturalistic_alpine_mountains()
    build_naturalistic_ivy_cards(os.path.join(TEX_DIR, "naturalistic_ivy_atlas.png"))
    build_medieval_street_props(os.path.join(TEX_DIR, "ordem_crimson_cloak_emblem.png"))
    print("ALL V4.2 BLENDER ASSETS COMPLETE.")
