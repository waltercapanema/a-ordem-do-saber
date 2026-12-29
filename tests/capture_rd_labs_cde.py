"""
A Ordem do Saber — R&D Program (Labs C, D, E) 1920x1080 Capture, Video & Metrics Protocol
Captures:
  - Lab C (Gaussian Splatting + Rapier Tavern):
      * labC_01_tavern_splat_1080p.png (3DGS Tavern + 3D Warrior + settled Rapier crates)
      * labC_02_rapier_colliders_1080p.png (Wireframe Rapier colliders overlaid on 3DGS)
      * labC_03_warrior_occlusion_1080p.png (Close-up of 3D Warrior lighting & depth occlusion)
      * labC_exploration.mp4 (Smooth camera orbit + live physics crate drop & bounce!)
  - Lab D (Blender Cycles UV2 Lightmapping):
      * labD_01_cycles_lightmap_on_1080p.png (Lightmap ON — Direct+Indirect Denoised GI)
      * labD_02_cycles_lightmap_off_1080p.png (A/B Lightmap OFF)
      * labD_03_debug_lightmap_only_1080p.png (Needle-style Debug: Show Only Lightmap)
      * labD_exploration.mp4 (Smooth courtyard exploration orbit)
  - Lab E (Coherent 1:7.5 Realistic Characters):
      * labE_01_trio_front_1080p.png (Warrior + Innkeeper + Grounded Sentinel front lineup)
      * labE_02_trio_back_1080p.png (Back lineup verifying cape-free warrior & full legs)
      * labE_03_innkeeper_closeup_1080p.png (Mestre Aldric close-up with tankard & zero clip)
      * labE_04_sentinel_closeup_1080p.png (Sentinel close-up verifying full greaves & boots)
      * labE_showcase.mp4 (Turntable + animation cycling video)
"""
import asyncio
import base64
import json
import math
import subprocess
from pathlib import Path
from playwright.async_api import async_playwright

OUT_DIR = Path("/home/antigravity/ordem-do-saber/docs/audit/rd_labs_cde")
OUT_DIR.mkdir(parents=True, exist_ok=True)
URL_BASE = "http://localhost:5173/"


def encode_mp4(frames_dir: Path, out_mp4: Path, fps: int = 12):
    cmd = [
        "ffmpeg", "-y", "-framerate", str(fps),
        "-i", str(frames_dir / "frame_%03d.png"),
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "22",
        str(out_mp4),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for f in frames_dir.glob("frame_*.png"):
        f.unlink(missing_ok=True)


async def capture_canvas(page, expr_render: str, out_file: Path):
    res = await page.evaluate(expr_render)
    raw = base64.b64decode(res["dataUrl"].split(",")[1])
    out_file.write_bytes(raw)
    return {k: v for k, v in res.items() if k != "dataUrl"}


async def run_lab_c(browser):
    ctx = await browser.new_context(viewport={"width": 1920, "height": 1080})
    await ctx.add_init_script("window.__CAPTURE_PAUSE__ = true;")
    page = await ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(f"pageerror: {e}"))
    page.on("console", lambda m: errs.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)

    await page.goto(f"{URL_BASE}lab_c.html", wait_until="domcontentloaded")
    await page.wait_for_function("() => Boolean(window.__LAB_C__ && window.__LAB_C__.ready)", timeout=60000)
    await page.wait_for_timeout(600)

    def render_js(preset_idx: int, colliders: bool):
        return f"""async () => {{
            const s = window.__LAB_C__;
            s.toggleColliders({str(colliders).lower()});
            s.setCameraPreset({preset_idx});
            s.renderer.render(s.scene, s.camera);
            await new Promise((r) => setTimeout(r, 260));
            const t0 = performance.now();
            s.renderer.render(s.scene, s.camera);
            const fms = Number((performance.now() - t0).toFixed(1));
            const mem = performance.memory ? Number((performance.memory.usedJSHeapSize / 1048576).toFixed(1)) : null;
            return {{
                dataUrl: s.renderer.domElement.toDataURL('image/png'),
                loadMs: s.loadMs,
                splatCount: s.splatCount,
                colliderCount: s.colliderCount,
                calls: s.renderer.info.render.calls,
                triangles: s.renderer.info.render.triangles,
                frameMsSwiftShader: fms,
                heapMb: mem,
            }};
        }}"""

    m1 = await capture_canvas(page, render_js(0, False), OUT_DIR / "labC_01_tavern_splat_1080p.png")
    print("[Lab C] Captured labC_01_tavern_splat_1080p.png", m1)
    m2 = await capture_canvas(page, render_js(0, True), OUT_DIR / "labC_02_rapier_colliders_1080p.png")
    print("[Lab C] Captured labC_02_rapier_colliders_1080p.png", m2)
    m3 = await capture_canvas(page, render_js(2, False), OUT_DIR / "labC_03_warrior_occlusion_1080p.png")
    print("[Lab C] Captured labC_03_warrior_occlusion_1080p.png", m3)

    # Record 24-frame exploration + live physics drop video at 1280x720 (fast on SwiftShader, crisp mp4)
    await page.set_viewport_size({"width": 1280, "height": 720})
    fdir = OUT_DIR / "_frames_c"
    fdir.mkdir(exist_ok=True)
    for i in range(24):
        ang = -0.65 + (i / 23.0) * 1.30
        cx = math.sin(ang) * 4.3
        cz = math.cos(ang) * 4.1
        spawn = "true" if i == 6 else "false"
        show_col = "true" if 14 <= i <= 19 else "false"
        b64 = await page.evaluate(f"""() => {{
            const s = window.__LAB_C__;
            if ({spawn}) s.spawnProp(0.2, 2.9, -1.5);
            s.toggleColliders({show_col});
            for (let k = 0; k < 4; k++) s.world.step();
            for (const item of s.dynamicBodies) {{
                const t = item.body.translation();
                const r = item.body.rotation();
                item.mesh.position.set(t.x, t.y, t.z);
                item.mesh.quaternion.set(r.x, r.y, r.z, r.w);
            }}
            if (s.warriorMixer) s.warriorMixer.update(0.08);
            s.camera.position.set({cx:.3f}, 2.0, {cz:.3f});
            s.controls.target.set(-0.2, 1.3, -1.5);
            s.controls.update();
            s.renderer.render(s.scene, s.camera);
            return s.renderer.domElement.toDataURL('image/png');
        }}""")
        (fdir / f"frame_{i:03d}.png").write_bytes(base64.b64decode(b64.split(",")[1]))
    encode_mp4(fdir, OUT_DIR / "labC_exploration.mp4", fps=8)
    print("[Lab C] Encoded labC_exploration.mp4")

    await ctx.close()
    return {"shots": [m1, m2, m3], "consoleErrors": errs, "video": "labC_exploration.mp4"}


async def run_lab_d(browser):
    ctx = await browser.new_context(viewport={"width": 1920, "height": 1080})
    await ctx.add_init_script("window.__CAPTURE_PAUSE__ = true;")
    page = await ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(f"pageerror: {e}"))
    page.on("console", lambda m: errs.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)

    await page.goto(f"{URL_BASE}lab_d.html", wait_until="domcontentloaded")
    await page.wait_for_function("() => Boolean(window.__LAB_D__ && window.__LAB_D__.ready)", timeout=60000)
    await page.wait_for_timeout(600)

    def render_js(mode: str):
        return f"""() => {{
            const s = window.__LAB_D__;
            s.setLightmapMode('{mode}');
            s.camera.position.set(0.3, 2.25, 8.6);
            s.controls.target.set(0.2, 2.2, -5.0);
            s.controls.update();
            const t0 = performance.now();
            s.renderer.render(s.scene, s.camera);
            const fms = Number((performance.now() - t0).toFixed(1));
            const mem = performance.memory ? Number((performance.memory.usedJSHeapSize / 1048576).toFixed(1)) : null;
            return {{
                dataUrl: s.renderer.domElement.toDataURL('image/png'),
                mode: '{mode}',
                loadMs: s.loadMs,
                calls: s.renderer.info.render.calls,
                triangles: s.renderer.info.render.triangles,
                frameMsSwiftShader: fms,
                heapMb: mem,
            }};
        }}"""

    m1 = await capture_canvas(page, render_js("on"), OUT_DIR / "labD_01_cycles_lightmap_on_1080p.png")
    print("[Lab D] Captured labD_01_cycles_lightmap_on_1080p.png", m1)
    m2 = await capture_canvas(page, render_js("off"), OUT_DIR / "labD_02_cycles_lightmap_off_1080p.png")
    print("[Lab D] Captured labD_02_cycles_lightmap_off_1080p.png", m2)
    m3 = await capture_canvas(page, render_js("debug"), OUT_DIR / "labD_03_debug_lightmap_only_1080p.png")
    print("[Lab D] Captured labD_03_debug_lightmap_only_1080p.png", m3)

    # Record 20-frame courtyard exploration video at 1280x720
    await page.set_viewport_size({"width": 1280, "height": 720})
    fdir = OUT_DIR / "_frames_d"
    fdir.mkdir(exist_ok=True)
    for i in range(20):
        t = i / 19.0
        cx = -2.2 + t * 4.4
        cz = 9.0 - t * 4.0
        mode = "debug" if 13 <= i <= 16 else "on"
        b64 = await page.evaluate(f"""() => {{
            const s = window.__LAB_D__;
            s.setLightmapMode('{mode}');
            s.camera.position.set({cx:.3f}, 2.25, {cz:.3f});
            s.controls.target.set(0.2, 2.2, -5.0);
            s.controls.update();
            s.renderer.render(s.scene, s.camera);
            return s.renderer.domElement.toDataURL('image/png');
        }}""")
        (fdir / f"frame_{i:03d}.png").write_bytes(base64.b64decode(b64.split(",")[1]))
    encode_mp4(fdir, OUT_DIR / "labD_exploration.mp4", fps=8)
    print("[Lab D] Encoded labD_exploration.mp4")

    await ctx.close()
    return {"shots": [m1, m2, m3], "consoleErrors": errs, "video": "labD_exploration.mp4"}


async def run_lab_e(browser):
    ctx = await browser.new_context(viewport={"width": 1920, "height": 1080})
    await ctx.add_init_script("window.__CAPTURE_PAUSE__ = true;")
    page = await ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(f"pageerror: {e}"))
    page.on("console", lambda m: errs.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)

    await page.goto(f"{URL_BASE}lab_e.html", wait_until="domcontentloaded")
    await page.wait_for_function("() => Boolean(window.__LAB_E__ && window.__LAB_E__.ready)", timeout=60000)
    await page.wait_for_timeout(600)

    def render_js(preset: str):
        return f"""() => {{
            const s = window.__LAB_E__;
            s.setPreset('{preset}');
            const t0 = performance.now();
            s.renderer.render(s.scene, s.camera);
            const fms = Number((performance.now() - t0).toFixed(1));
            const mem = performance.memory ? Number((performance.memory.usedJSHeapSize / 1048576).toFixed(1)) : null;
            return {{
                dataUrl: s.renderer.domElement.toDataURL('image/png'),
                preset: '{preset}',
                loadMs: s.loadMs,
                calls: s.renderer.info.render.calls,
                triangles: s.renderer.info.render.triangles,
                frameMsSwiftShader: fms,
                heapMb: mem,
            }};
        }}"""

    m1 = await capture_canvas(page, render_js("front"), OUT_DIR / "labE_01_trio_front_1080p.png")
    print("[Lab E] Captured labE_01_trio_front_1080p.png", m1)
    m2 = await capture_canvas(page, render_js("back"), OUT_DIR / "labE_02_trio_back_1080p.png")
    print("[Lab E] Captured labE_02_trio_back_1080p.png", m2)
    m3 = await capture_canvas(page, render_js("innkeeper"), OUT_DIR / "labE_03_innkeeper_closeup_1080p.png")
    print("[Lab E] Captured labE_03_innkeeper_closeup_1080p.png", m3)
    m4 = await capture_canvas(page, render_js("sentinel"), OUT_DIR / "labE_04_sentinel_closeup_1080p.png")
    print("[Lab E] Captured labE_04_sentinel_closeup_1080p.png", m4)

    # Record 24-frame turntable + animation video at 1280x720
    await page.set_viewport_size({"width": 1280, "height": 720})
    fdir = OUT_DIR / "_frames_e"
    fdir.mkdir(exist_ok=True)
    for i in range(24):
        ang = (i / 24.0) * math.pi * 2.0
        cx = math.sin(ang) * 4.4
        cz = math.cos(ang) * 4.4
        cycle = "true" if i == 12 else "false"
        b64 = await page.evaluate(f"""() => {{
            const s = window.__LAB_E__;
            if ({cycle}) s.cycleAnimations();
            for (const c of s.chars) {{
                if (c.mixer) c.mixer.update(0.10);
            }}
            s.camera.position.set({cx:.3f}, 1.48, {cz:.3f});
            s.controls.target.set(0.0, 0.98, 0.0);
            s.controls.update();
            s.renderer.render(s.scene, s.camera);
            return s.renderer.domElement.toDataURL('image/png');
        }}""")
        (fdir / f"frame_{i:03d}.png").write_bytes(base64.b64decode(b64.split(",")[1]))
    encode_mp4(fdir, OUT_DIR / "labE_showcase.mp4", fps=8)
    print("[Lab E] Encoded labE_showcase.mp4")

    await ctx.close()
    return {"shots": [m1, m2, m3, m4], "consoleErrors": errs, "video": "labE_showcase.mp4"}


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=True,
            args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist"],
        )
        res_c = await run_lab_c(browser)
        res_d = await run_lab_d(browser)
        res_e = await run_lab_e(browser)
        await browser.close()

    report = {"labC": res_c, "labD": res_d, "labE": res_e}
    (OUT_DIR / "rd_labs_cde_metrics.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("Saved rd_labs_cde_metrics.json cleanly!")


if __name__ == "__main__":
    asyncio.run(main())
