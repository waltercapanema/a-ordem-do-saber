"""
Protocolo Obrigatório v4.3 (8 Capturas Reais 1920x1080 + 4 Testes A/B + Biomecânica + Telemetria):
Captura os 8 enquadramentos Full HD, os 4 testes A/B (Iluminação, Atmosfera, Reflexos, Vegetação)
e registra telemetria real de draw calls, triângulos, biomecânica e erros de console.
"""
import base64
import json
import os
import sys
import time
from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT_DIR = os.path.join(ROOT, "docs", "audit", "v50_1080p")
os.makedirs(OUT_DIR, exist_ok=True)


def run_protocol(url: str = "http://localhost:5173"):
    console_errors = []
    report = {
        "version": "v5.0",
        "url": url,
        "resolution": "1920x1080",
        "consoleErrors": console_errors,
        "shots": {},
        "abTests": {},
        "biomechanics": {},
    }

    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path="/usr/bin/google-chrome",
            headless=True,
            args=[
                "--use-gl=angle",
                "--use-angle=swiftshader",
                "--enable-webgl",
                "--enable-unsafe-swiftshader",
                "--ignore-gpu-blocklist",
                "--no-sandbox",
            ],
        )
        context = browser.new_context(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
        page = context.new_page()
        page.add_init_script("""
            const _raf = window.requestAnimationFrame.bind(window);
            window.__CAPTURE_PAUSE__ = false;
            window.requestAnimationFrame = (cb) => window.__CAPTURE_PAUSE__ ? 0 : _raf(cb);
        """)
        page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: console_errors.append(str(e)))

        def snap_canvas(out_path: str):
            t0 = time.time()
            res = page.evaluate("""() => {
                window.__CAPTURE_PAUSE__ = true;
                const g = window.__ORDEM_DO_SABER__;
                const r = g.rendererManager.renderer;
                r.render(g.rendererManager.scene, g.rendererManager.camera);
                const info = {
                    calls: r.info.render.calls,
                    triangles: r.info.render.triangles,
                    geometries: r.info.memory.geometries,
                    textures: r.info.memory.textures,
                };
                const dataUrl = document.getElementById('game-canvas').toDataURL('image/png');
                return { dataUrl, info };
            }""")
            with open(out_path, "wb") as f:
                f.write(base64.b64decode(res["dataUrl"].split(",", 1)[1]))
            res["info"]["swiftShaderRenderSec"] = round(time.time() - t0, 2)
            return res["info"]

        def set_cam(cam_pos, look_pos):
            page.evaluate(
                """([cp, lp]) => {
                    const g = window.__ORDEM_DO_SABER__;
                    const Vec3 = g.player.position.constructor;
                    g.cameraCtrl.setPreset('DIALOGUE',
                        new Vec3(cp[0], cp[1], cp[2]),
                        new Vec3(lp[0], lp[1], lp[2]),
                        true
                    );
                    g.rendererManager.camera.position.set(cp[0], cp[1], cp[2]);
                    g.rendererManager.camera.lookAt(lp[0], lp[1], lp[2]);
                    g.rendererManager.camera.updateMatrixWorld();
                }""",
                [cam_pos, look_pos],
            )

        print(f"Abrindo {url} em 1920x1080 (v5.0) ...")
        page.goto(url, wait_until="domcontentloaded", timeout=30000)
        page.wait_for_function("() => Boolean(window.__ORDEM_DO_SABER__)", timeout=90000)
        page.evaluate("""() => {
            window.__CAPTURE_PAUSE__ = true;
            const g = window.__ORDEM_DO_SABER__;
            const Vec3 = g.player.position.constructor;
            g.ui.hideLoading();
            const hud = document.getElementById('hud-root');
            if (hud) hud.style.display = 'none';
            g.rendererManager.renderer.setPixelRatio(1);
            g.rendererManager.renderer.setSize(1920, 1080);
            g.player.teleport(new Vec3(-1.3, 0, 11.2), Math.PI);
            g.player.root.position.set(-1.3, 0, 11.2);
            g.player.root.rotation.y = Math.PI;
            g.player.playAnim('Walk', 0.01);
            g.player.mixer.update(0.30);
            g.player.root.updateMatrixWorld(true);
        }""")

        # 1. Biomechanics measurements across poses
        bio = page.evaluate("""() => {
            const g = window.__ORDEM_DO_SABER__;
            const poses = ['Idle', 'Walk', 'Run', 'AttackLight', 'AttackHeavy', 'Block'];
            const out = {};
            for (const p of poses) {
                g.player.playAnim(p, 0.01);
                g.player.mixer.update(0.28);
                out[p] = g.player.getBiomechanicsMetrics();
            }
            g.player.playAnim('Walk', 0.01);
            g.player.mixer.update(0.30);
            return out;
        }""")
        report["biomechanics"] = bio
        print("  [BIO]", json.dumps(bio["Walk"]))

        # 2. 8 Required Full HD 1920x1080 Shots
        shots = [
            ("01_hero_street_1080p.png", [-1.6, 2.25, 16.0], [0.4, 2.3, -14.0]),
            ("02_warrior_back_cloak_1080p.png", [-1.25, 1.48, 13.45], [-1.3, 1.15, 11.2]),
            ("03_warrior_front_1080p.png", [-2.65, 1.38, 8.65], [-1.3, 1.08, 11.2]),
            ("04_tavern_ivy_puddle_1080p.png", [-1.5, 2.2, 10.2], [7.2, 2.4, 4.0]),
            ("05_left_buildings_props_1080p.png", [4.2, 2.6, 10.8], [-8.2, 2.4, -1.2]),
            ("06_gatehouse_citadel_1080p.png", [1.2, 2.9, -2.8], [2.4, 5.2, -26.0]),
        ]
        for fname, cp, lp in shots:
            set_cam(cp, lp)
            info = snap_canvas(os.path.join(OUT_DIR, fname))
            report["shots"][fname] = {"cam": cp, "look": lp, **info}
            print(f"  [OK 1080p] {fname} -> calls={info['calls']}, tris={info['triangles']}, {info['swiftShaderRenderSec']}s", flush=True)
            if fname == "01_hero_street_1080p.png":
                hud_tmp = os.path.join(OUT_DIR, "_hud_overlay.png")
                page.evaluate("""() => {
                    const c = document.getElementById('game-canvas');
                    if (c) c.style.visibility = 'hidden';
                    document.documentElement.style.background = 'transparent';
                    document.body.style.background = 'transparent';
                    const hud = document.getElementById('hud-root');
                    if (hud) hud.style.display = 'block';
                }""")
                page.screenshot(path=hud_tmp, omit_background=True, animations="disabled", timeout=30000)
                page.evaluate("""() => {
                    const hud = document.getElementById('hud-root');
                    if (hud) hud.style.display = 'none';
                    const c = document.getElementById('game-canvas');
                    if (c) c.style.visibility = 'visible';
                }""")
                from PIL import Image
                base = Image.open(os.path.join(OUT_DIR, fname)).convert("RGBA")
                overlay = Image.open(hud_tmp).convert("RGBA")
                for box in [(16, 14, 455, 105), (1740, 14, 1906, 178), (1598, 170, 1906, 320), (495, 1020, 1425, 1068)]:
                    base.paste(overlay.crop(box), box[:2])
                base.convert("RGB").save(
                    os.path.join(OUT_DIR, "01b_hero_street_with_hud_1080p.png")
                )
                os.remove(hud_tmp)
                print("  [OK 1080p] 01b_hero_street_with_hud_1080p.png (HUD visível)", flush=True)

        # Shot 07: Combat Action
        page.evaluate("""() => {
            const g = window.__ORDEM_DO_SABER__;
            const Vec3 = g.player.position.constructor;
            g.player.teleport(new Vec3(1.4, 0, -3.4), Math.PI * 0.72);
            g.player.root.position.set(1.4, 0, -3.4);
            g.player.root.rotation.y = Math.PI * 0.72;
            g.player.playAnim('AttackLight', 0.01);
            g.player.mixer.update(0.32);
            g.player.root.updateMatrixWorld(true);
        }""")
        set_cam([-1.4, 1.85, -0.4], [2.2, 1.25, -3.8])
        info = snap_canvas(os.path.join(OUT_DIR, "07_combat_action_1080p.png"))
        report["shots"]["07_combat_action_1080p.png"] = info
        print(f"  [OK 1080p] 07_combat_action_1080p.png -> calls={info['calls']}, tris={info['triangles']}")

        # Shot 08: Tavern Interior
        page.evaluate("""() => {
            const g = window.__ORDEM_DO_SABER__;
            g.rendererManager.setInteriorAtmosphere(true);
            g.atmosphere.setInteriorMode(true);
            g.village.group.visible = false;
            g.tavern.setVisible(true);
            g.player.root.visible = false;
        }""")
        set_cam([90.4, 2.0, 4.2], [87.2, 1.45, -2.0])
        info = snap_canvas(os.path.join(OUT_DIR, "08_tavern_interior_1080p.png"))
        report["shots"]["08_tavern_interior_1080p.png"] = info
        print(f"  [OK 1080p] 08_tavern_interior_1080p.png -> calls={info['calls']}, tris={info['triangles']}")

        # 3. 4 Mandatory A/B Comparisons (Lighting, Atmosphere, Reflections, Foliage) on Hero Street Angle
        page.evaluate("""() => {
            const g = window.__ORDEM_DO_SABER__;
            const Vec3 = g.player.position.constructor;
            g.rendererManager.setInteriorAtmosphere(false);
            g.atmosphere.setInteriorMode(false);
            g.tavern.setVisible(false);
            g.village.group.visible = true;
            g.player.root.visible = true;
            g.player.teleport(new Vec3(-1.3, 0, 11.2), Math.PI);
            g.player.root.position.set(-1.3, 0, 11.2);
            g.player.root.rotation.y = Math.PI;
            g.player.playAnim('Walk', 0.01);
            g.player.mixer.update(0.30);
            g.rendererManager.renderer.setSize(1280, 720);
        }""")
        set_cam([-1.6, 2.25, 16.0], [0.4, 2.3, -14.0])

        # A/B 1: Lighting / GI / Shadows OFF
        page.evaluate("""() => {
            const g = window.__ORDEM_DO_SABER__;
            g.rendererManager.sunLight.castShadow = false;
            g.rendererManager.lightProbe.visible = false;
            g.rendererManager.scene.environmentIntensity = 0.08;
        }""")
        report["abTests"]["lighting_off"] = snap_canvas(os.path.join(OUT_DIR, "ab_01_lighting_off.png"))
        page.evaluate("""() => {
            const g = window.__ORDEM_DO_SABER__;
            g.rendererManager.sunLight.castShadow = true;
            g.rendererManager.lightProbe.visible = true;
            g.rendererManager.scene.environmentIntensity = 0.62;
        }""")

        # A/B 2: Atmosphere / Fog OFF
        page.evaluate("""() => {
            const g = window.__ORDEM_DO_SABER__;
            g.__savedFog = g.rendererManager.scene.fog;
            g.rendererManager.scene.fog = null;
            g.atmosphere.setEnabled(false);
        }""")
        report["abTests"]["atmosphere_off"] = snap_canvas(os.path.join(OUT_DIR, "ab_02_atmosphere_off.png"))
        page.evaluate("""() => {
            const g = window.__ORDEM_DO_SABER__;
            g.rendererManager.scene.fog = g.__savedFog;
            g.atmosphere.setEnabled(true);
        }""")

        # A/B 3: Reflections OFF
        page.evaluate("() => window.__ORDEM_DO_SABER__.village.setPlanarReflectionEnabled(false)")
        report["abTests"]["reflections_off"] = snap_canvas(os.path.join(OUT_DIR, "ab_03_reflections_off.png"))
        page.evaluate("() => window.__ORDEM_DO_SABER__.village.setPlanarReflectionEnabled(true)")

        # A/B 4: Foliage OFF
        page.evaluate("() => window.__ORDEM_DO_SABER__.village.setFoliageEnabled(false)")
        report["abTests"]["foliage_off"] = snap_canvas(os.path.join(OUT_DIR, "ab_04_foliage_off.png"))
        page.evaluate("() => window.__ORDEM_DO_SABER__.village.setFoliageEnabled(true)")

        print("  [OK A/B] All 4 A/B comparisons captured.")
        browser.close()

    rep_path = os.path.join(OUT_DIR, "v50_protocol_metrics.json")
    with open(rep_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    print(f"Protocolo v4.3 concluído | Console errors: {len(console_errors)} | {rep_path}")


if __name__ == "__main__":
    run_protocol(sys.argv[1] if len(sys.argv) > 1 else "http://localhost:5173")
