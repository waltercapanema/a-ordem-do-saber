"""
Captura real em WebGL 2 (Three.js + Playwright) da cena Hero Street Slice v4.0
para validação artística comparativa frente à referência oficial e aos renders do Blender.
"""
import base64
import json
import os
import sys
from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT_DIR = os.path.join(ROOT, "docs", "audit", "v4_threejs")
os.makedirs(OUT_DIR, exist_ok=True)


def run_capture(url: str = "http://localhost:5173"):
    console_errors = []
    report = {
        "url": url,
        "resolution": "1280x720",
        "consoleErrors": console_errors,
        "shots": {},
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
        context = browser.new_context(viewport={"width": 1280, "height": 720})
        page = context.new_page()
        page.add_init_script("""
            const _raf = window.requestAnimationFrame.bind(window);
            let _pending = [];
            window.__CAPTURE_PAUSE__ = false;
            window.__RESUME_RAF__ = () => {
                window.__CAPTURE_PAUSE__ = false;
                const q = _pending;
                _pending = [];
                for (const cb of q) _raf(cb);
            };
            window.requestAnimationFrame = (cb) => {
                if (window.__CAPTURE_PAUSE__) {
                    _pending.push(cb);
                    return 0;
                }
                return _raf(cb);
            };
        """)
        page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: console_errors.append(str(e)))

        def snap_canvas(filename: str):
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
            out_path = os.path.join(OUT_DIR, filename)
            with open(out_path, "wb") as f:
                f.write(base64.b64decode(res["dataUrl"].split(",", 1)[1]))
            return out_path, res["info"]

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

        print(f"Abrindo {url} ...")
        page.goto(url, wait_until="domcontentloaded", timeout=30000)
        page.wait_for_function("() => Boolean(window.__ORDEM_DO_SABER__)", timeout=60000)
        # Immediately pause continuous SwiftShader loop so each shot renders deterministically
        page.evaluate("""() => {
            window.__CAPTURE_PAUSE__ = true;
            const g = window.__ORDEM_DO_SABER__;
            const Vec3 = g.player.position.constructor;
            g.ui.hideLoading();
            const hud = document.getElementById('hud-root');
            if (hud) hud.style.display = 'none';
            g.player.teleport(new Vec3(-1.3, 0, 11.2), Math.PI);
            g.player.root.position.set(-1.3, 0, 11.2);
            g.player.root.rotation.y = Math.PI;
            g.player.root.updateMatrixWorld(true);
        }""")

        shots = [
            # 1. Exact reference composition: warrior in left foreground walking north,
            # Taverna do Saber + Mestre Aldric + reflective puddle on right,
            # gnarled tree + houses + cart on left, gatehouse + alpine mountains + castle ahead
            ("01_hero_street_reference_angle.png", [-1.6, 2.25, 16.0], [0.4, 2.1, -14.0]),
            # 2. Warrior front/3/4 close-up in golden-hour lighting (camera north of warrior looking south-east)
            ("02_warrior_closeup_threejs.png", [-2.6, 1.35, 8.6], [-1.3, 1.05, 11.2]),
            # 3. Taverna do Saber facade + Mestre Aldric + reflective puddle + barrels/lanterns
            ("03_tavern_and_aldric_threejs.png", [-1.5, 2.2, 10.2], [7.2, 2.4, 4.0]),
            # 4. Left buildings (Half-Timbered House + Blacksmith Forge) + Wooden Cart + Poly Haven Tree/Foliage
            ("04_left_buildings_and_foliage_threejs.png", [4.2, 2.6, 10.8], [-8.2, 2.4, -1.2]),
            # 5. Fortified Round-Tower Gatehouse + Enemy Knight + Alpine Mountains & Hilltop Castle
            ("05_gatehouse_and_enemy_threejs.png", [1.4, 2.7, -4.2], [-0.4, 3.2, -26.0]),
        ]

        for fname, cp, lp in shots:
            set_cam(cp, lp)
            path, info = snap_canvas(fname)
            report["shots"][fname] = {"cam": cp, "look": lp, **info}
            print(f"  [OK] {fname} -> calls={info['calls']}, tris={info['triangles']}")

        # 6. Tavern Interior with Mestre Aldric
        page.evaluate("""() => {
            const g = window.__ORDEM_DO_SABER__;
            g.rendererManager.setInteriorAtmosphere(true);
            g.atmosphere.setInteriorMode(true);
            g.village.group.visible = false;
            g.tavern.setVisible(true);
            g.player.root.visible = false;
        }""")
        set_cam([90.4, 2.0, 4.2], [87.2, 1.45, -2.0])
        path, info = snap_canvas("06_tavern_interior_threejs.png")
        report["shots"]["06_tavern_interior_threejs.png"] = {
            "cam": [90.4, 2.0, 4.2],
            "look": [87.2, 1.45, -2.0],
            **info,
        }
        print(f"  [OK] 06_tavern_interior_threejs.png -> calls={info['calls']}, tris={info['triangles']}")

        browser.close()

    rep_path = os.path.join(OUT_DIR, "capture_v4_metrics.json")
    with open(rep_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    print(f"Métricas salvas em {rep_path} | Console errors: {len(console_errors)}")
    if console_errors:
        for e in console_errors[:10]:
            print("  ERR:", e)


if __name__ == "__main__":
    run_capture(sys.argv[1] if len(sys.argv) > 1 else "http://localhost:5173")
