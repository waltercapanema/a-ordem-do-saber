"""
A Ordem do Saber — Visual R&D Lab Runner
Executa:
1. Validação em 3 Ambientes (Blender Cycles x Babylon.js glTF Viewer x Three.js LAB A)
2. Capturas 1920x1080 idênticas em LAB A (WebGL 2) e LAB B (WebGPURenderer + TSL)
3. 11 Experimentos A/B individuais (HDRI, Lightmap, LightProbe, AO, Contact Shadows, Volumetric, Aerial Fog, Reflections, PBR, Vegetation, PostFX)
4. Vídeo real de navegação da cena experimental 30x30m (H.264 @ 30 FPS via ffmpeg)
"""
import base64
import json
import os
import subprocess
import sys
import math
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RD_DOCS = os.path.join(ROOT, "docs", "rd_lab")
VAL_DIR = os.path.join(RD_DOCS, "validation")
LABA_DIR = os.path.join(RD_DOCS, "lab_a")
LABB_DIR = os.path.join(RD_DOCS, "lab_b")
FRAMES_DIR = os.path.join(RD_DOCS, "_nav_frames")
for d in (VAL_DIR, LABA_DIR, LABB_DIR, FRAMES_DIR):
    os.makedirs(d, exist_ok=True)


def save_b64(data_url: str, path: str):
    with open(path, "wb") as f:
        f.write(base64.b64decode(data_url.split(",", 1)[1]))


def run_suite(base_url: str = "http://localhost:5173"):
    metrics = {"labA": {}, "labB": {}, "ab": {}, "validation": {}, "consoleErrors": {"labA": [], "labB": [], "viewer": []}}

    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path="/usr/bin/google-chrome",
            headless=True,
            args=[
                "--use-gl=angle", "--use-angle=swiftshader",
                "--enable-webgl", "--enable-unsafe-swiftshader",
                "--ignore-gpu-blocklist", "--no-sandbox",
            ],
        )

        # ------------------------------------------------------------------
        # 1. INDEPENDENT glTF VIEWER (Babylon.js) — 3-Environment Calibration
        # ------------------------------------------------------------------
        qc_assets = [
            ("/assets/rd_lab/qc_damaged_helmet.glb", "qc_damaged_helmet"),
            ("/assets/rd_lab/rd_medieval_building.glb", "rd_medieval_building"),
            ("/assets/characters/guerreiro_ordem.glb", "guerreiro_ordem"),
            ("/assets/v5_source/antique_estoc/antique_estoc_1k.gltf", "antique_estoc"),
        ]
        try:
            vpage = browser.new_context(viewport={"width": 640, "height": 480}, device_scale_factor=1).new_page()
            vpage.on("console", lambda m: metrics["consoleErrors"]["viewer"].append(m.text) if m.type == "error" else None)
            vpage.goto(f"{base_url}/rd-lab-viewer.html", wait_until="load", timeout=30000)
            vpage.wait_for_function("() => Boolean(window.__INDEPENDENT_VIEWER__)", timeout=20000)
            for url, tag in qc_assets:
                du = vpage.evaluate("async (u) => await window.__INDEPENDENT_VIEWER__.loadAndSnap(u)", url)
                save_b64(du, os.path.join(VAL_DIR, f"babylon_{tag}.png"))
                print(f"  [BABYLON glTF OK] {tag}", flush=True)
            vpage.close()
        except Exception as e:
            print(f"  [BABYLON WARN] Independent viewer fallback: {e}", flush=True)

        # ------------------------------------------------------------------
        # 2. LAB A — Three.js WebGL 2 (1920x1080 + QC + 11 A/B + Nav Video)
        # ------------------------------------------------------------------
        ctx_a = browser.new_context(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
        page_a = ctx_a.new_page()
        page_a.add_init_script("window.__CAPTURE_PAUSE__ = true;")
        page_a.on("console", lambda m: metrics["consoleErrors"]["labA"].append(m.text) if m.type == "error" else None)
        page_a.goto(f"{base_url}/rd-lab-a.html", wait_until="domcontentloaded", timeout=30000)
        page_a.wait_for_function("() => Boolean(window.__RD_LAB__)", timeout=90000)
        print("  [LAB A READY] Three.js WebGL 2", flush=True)

        # 2a. Three.js QC isolated renders for 3-environment comparison
        page_a.evaluate("() => window.__RD_LAB__.setSize(640, 480)")
        for url, tag in qc_assets:
            res = page_a.evaluate("async (u) => { await window.__RD_LAB__.showIsolatedQC(u); return window.__RD_LAB__.snap(); }", url)
            save_b64(res["dataUrl"], os.path.join(VAL_DIR, f"threejs_{tag}.png"))
            metrics["validation"][tag] = res["stats"]
            # Stitch 3-environment comparison sheet: Blender Cycles | Babylon.js | Three.js WebGL 2
            panels = []
            for p_path, lbl in [
                (os.path.join(VAL_DIR, f"blender_{tag}.png"), "1. BLENDER CYCLES (AgX)"),
                (os.path.join(VAL_DIR, f"babylon_{tag}.png"), "2. BABYLON.JS (glTF INDEP.)"),
                (os.path.join(VAL_DIR, f"threejs_{tag}.png"), "3. THREE.JS WEBGL 2 (ACES)"),
            ]:
                if os.path.exists(p_path):
                    panels.append((Image.open(p_path).resize((640, 480)), lbl))
            if panels:
                sheet = Image.new("RGB", (640 * len(panels), 516), (14, 17, 24))
                d = ImageDraw.Draw(sheet)
                for i, (im, lbl) in enumerate(panels):
                    sheet.paste(im, (i * 640, 36))
                    d.text((i * 640 + 16, 10), f"{tag.upper()} — {lbl}", fill=(235, 200, 110))
                sheet.save(os.path.join(VAL_DIR, f"compare_3env_{tag}.png"))
            print(f"  [3-ENV QC OK] compare_3env_{tag}.png", flush=True)

        page_a.evaluate("async () => await window.__RD_LAB__.showIsolatedQC(null)")

        # 2b. 3 Hero Views in 1920x1080 (LAB A)
        hero_cams = [
            ("01_hero_1080p.png", [-4.6, 2.45, 9.6], [1.4, 2.2, -4.4]),
            ("02_building_closeup_1080p.png", [-0.8, 2.25, 2.8], [3.4, 2.5, -5.2]),
            ("03_trees_puddle_1080p.png", [4.8, 1.95, 7.6], [-2.5, 2.0, -3.5]),
        ]
        page_a.evaluate("() => window.__RD_LAB__.setSize(1920, 1080)")
        for fname, cp, lp in hero_cams:
            res = page_a.evaluate("([c, l]) => { window.__RD_LAB__.setCamera(c, l); return window.__RD_LAB__.snap(); }", [cp, lp])
            save_b64(res["dataUrl"], os.path.join(LABA_DIR, f"labA_{fname}"))
            metrics["labA"][fname] = res["stats"]
            print(f"  [LAB A 1080p] labA_{fname} -> {res['stats']}", flush=True)

        # 2c. 11 Individual A/B Graphics Experiments (1280x720)
        page_a.evaluate("() => window.__RD_LAB__.setSize(1280, 720)")
        page_a.evaluate("([c, l]) => window.__RD_LAB__.setCamera(c, l)", [hero_cams[0][1], hero_cams[0][2]])
        base_res = page_a.evaluate("() => window.__RD_LAB__.snap()")
        save_b64(base_res["dataUrl"], os.path.join(LABA_DIR, "ab_00_all_on.png"))
        metrics["ab"]["all_on"] = base_res["stats"]

        experiments = [
            ("hdri", "ab_01_hdri_off.png"),
            ("lightmap", "ab_02_lightmap_off.png"),
            ("lightProbe", "ab_03_lightprobe_off.png"),
            ("ao", "ab_04_ao_off.png"),
            ("contactShadows", "ab_05_contact_shadows_off.png"),
            ("volumetric", "ab_06_volumetric_off.png"),
            ("aerialFog", "ab_07_aerial_fog_off.png"),
            ("reflections", "ab_08_reflections_off.png"),
            ("pbr", "ab_09_pbr_off.png"),
            ("vegetation", "ab_10_vegetation_off.png"),
            ("postfx", "ab_11_postfx_off.png"),
        ]
        for key, fname in experiments:
            res = page_a.evaluate(
                "(k) => { window.__RD_LAB__.setExperiment(k, false); const r = window.__RD_LAB__.snap(); window.__RD_LAB__.setExperiment(k, true); return r; }",
                key,
            )
            save_b64(res["dataUrl"], os.path.join(LABA_DIR, fname))
            metrics["ab"][f"{key}_off"] = res["stats"]
            print(f"  [A/B OK] {key:14s} OFF -> ms={res['stats']['renderMs']} calls={res['stats']['calls']} tris={res['stats']['triangles']}", flush=True)

        # 2d. Navigation Video (120 frames @ 30 FPS = 4s smooth fly-through at 960x540 -> scaled 1280x720 H.264)
        page_a.evaluate("() => window.__RD_LAB__.setSize(960, 540)")
        n_frames = 120
        for fi in range(n_frames):
            t = fi / (n_frames - 1)
            ang = -0.55 + t * 1.15
            rad = 10.6 - math.sin(t * math.pi) * 2.2
            cx = math.sin(ang) * rad
            cz = math.cos(ang) * rad
            cy = 2.35 + math.sin(t * math.pi) * 0.85
            res = page_a.evaluate(
                "([c, l, el]) => { window.__RD_LAB__.handles.update(el); window.__RD_LAB__.setCamera(c, l); return window.__RD_LAB__.snap(); }",
                [[cx, cy, cz], [1.2, 2.0, -3.5], fi * (1.0 / 30.0)],
            )
            save_b64(res["dataUrl"], os.path.join(FRAMES_DIR, f"frame_{fi:04d}.png"))
        vid_out = os.path.join(RD_DOCS, "rd_lab_navigation_30fps.mp4")
        subprocess.run(
            [
                "ffmpeg", "-y", "-framerate", "30",
                "-i", os.path.join(FRAMES_DIR, "frame_%04d.png"),
                "-vf", "scale=1280:720:flags=lanczos",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", vid_out,
            ],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        print(f"  [VIDEO OK] {vid_out} ({os.path.getsize(vid_out) // 1024} KB)", flush=True)
        ctx_a.close()

        # ------------------------------------------------------------------
        # 3. LAB B — Three.js WebGPURenderer + TSL (Identical 1920x1080 Views!)
        # ------------------------------------------------------------------
        ctx_b = browser.new_context(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
        page_b = ctx_b.new_page()
        page_b.add_init_script("window.__CAPTURE_PAUSE__ = true;")
        page_b.on("console", lambda m: metrics["consoleErrors"]["labB"].append(m.text) if m.type == "error" else None)
        page_b.goto(f"{base_url}/rd-lab-b.html", wait_until="domcontentloaded", timeout=30000)
        page_b.wait_for_function("() => Boolean(window.__RD_LAB__)", timeout=90000)
        print("  [LAB B READY] Three.js WebGPURenderer + TSL", flush=True)

        page_b.evaluate("() => window.__RD_LAB__.setSize(1920, 1080)")
        for fname, cp, lp in hero_cams:
            res = page_b.evaluate("async ([c, l]) => { window.__RD_LAB__.setCamera(c, l); return await window.__RD_LAB__.snap(); }", [cp, lp])
            save_b64(res["dataUrl"], os.path.join(LABB_DIR, f"labB_{fname}"))
            metrics["labB"][fname] = res["stats"]
            print(f"  [LAB B 1080p] labB_{fname} -> {res['stats']}", flush=True)
        ctx_b.close()
        browser.close()

    with open(os.path.join(RD_DOCS, "rd_lab_metrics.json"), "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2, ensure_ascii=False)
    print("=== VISUAL R&D LAB SUITE COMPLETE ===", flush=True)


if __name__ == "__main__":
    run_suite(sys.argv[1] if len(sys.argv) > 1 else "http://localhost:5173")
