"""
Protocolo de Validação v4.1 (Full HD 1920x1080 + Biomecânica + Vídeo Real de Gameplay):
1. Captura 7 enquadramentos reais em 1920x1080 WebGL 2 (incluindo capa/brasão, combate e cidadela).
2. Mede biomecânica real do esqueleto (quantidade de ossos, Hand IK offset em cm, Foot IK Y, deslizamento).
3. Captura sequência real de frames de gameplay (caminhada articulada + capa dinâmica + combate)
   e gera vídeo MP4/WebM real.
"""
import base64
import json
import os
import shutil
import subprocess
import sys
from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT_DIR = os.path.join(ROOT, "docs", "audit", "v41_1080p")
FRAMES_DIR = os.path.join(OUT_DIR, "video_frames")
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(FRAMES_DIR, exist_ok=True)


def run_capture(url: str = "http://localhost:5173", record_video: bool = True):
    console_errors = []
    report = {
        "url": url,
        "resolution": "1920x1080",
        "consoleErrors": console_errors,
        "shots": {},
        "biomechanics": {},
        "video": {},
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
        context = browser.new_context(viewport={"width": 1920, "height": 1080})
        page = context.new_page()
        page.add_init_script("""
            const _raf = window.requestAnimationFrame.bind(window);
            let _pending = [];
            window.__CAPTURE_PAUSE__ = false;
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

        def snap_canvas(out_path: str):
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

        print(f"Abrindo {url} em 1920x1080 ...")
        page.goto(url, wait_until="domcontentloaded", timeout=30000)
        page.wait_for_function("() => Boolean(window.__ORDEM_DO_SABER__)", timeout=90000)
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
            g.player.playAnim('Walk', 0.01);
            g.player.mixer.update(0.35);
            g.player.root.updateMatrixWorld(true);
        }""")

        # 1. Measure real skeletal biomechanics across poses
        bio = page.evaluate("""() => {
            const g = window.__ORDEM_DO_SABER__;
            const poses = ['Idle', 'Walk', 'Run', 'AttackLight', 'AttackHeavy', 'Block'];
            const out = {};
            for (const p of poses) {
                g.player.playAnim(p, 0.01);
                g.player.mixer.update(0.28);
                out[p] = g.player.getBiomechanicsMetrics();
            }
            // Restore natural walking mid-stride pose for hero street shot
            g.player.playAnim('Walk', 0.01);
            g.player.mixer.update(0.30);
            return out;
        }""")
        report["biomechanics"] = bio
        print("  [BIO]", json.dumps(bio["Walk"]))

        shots = [
            # 1. Main Reference Composition (1920x1080)
            ("01_hero_street_1080p.png", [-1.6, 2.25, 16.0], [0.4, 2.2, -14.0]),
            # 2. Warrior Back / Dark Plate Armor / Crimson Cloak with Golden Scales Emblem
            ("02_warrior_back_cloak_1080p.png", [-1.25, 1.48, 13.45], [-1.3, 1.15, 11.2]),
            # 3. Warrior Front 3/4 Close-Up (dark steel armor, face, boots on matte cobblestones)
            ("03_warrior_front_1080p.png", [-2.65, 1.38, 8.65], [-1.3, 1.08, 11.2]),
            # 4. Taverna do Saber with Climbing Ivy & Flowers + Mestre Aldric + Modulated Rainwater Puddle
            ("04_tavern_ivy_puddle_1080p.png", [-1.5, 2.2, 10.2], [7.2, 2.4, 4.0]),
            # 5. Left Buildings (Half-Timbered House + Forge) + Cart + Pines + Flowers + Stone Walls
            ("05_left_buildings_foliage_1080p.png", [4.2, 2.6, 10.8], [-8.2, 2.4, -1.2]),
            # 6. Fortified Gatehouse + Enemy Knight + Detailed Multi-Tower Citadel Castle on Snowy Alpine Ridge
            ("06_gatehouse_citadel_1080p.png", [1.4, 2.8, -3.5], [1.2, 4.2, -26.0]),
        ]

        for fname, cp, lp in shots:
            set_cam(cp, lp)
            info = snap_canvas(os.path.join(OUT_DIR, fname))
            report["shots"][fname] = {"cam": cp, "look": lp, **info}
            print(f"  [OK 1080p] {fname} -> calls={info['calls']}, tris={info['triangles']}")

        # 7. Combat Action Shot (Warrior executing AttackLight slash near Enemy Knight)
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
        report["shots"]["07_combat_action_1080p.png"] = {"calls": info["calls"], "triangles": info["triangles"]}
        print(f"  [OK 1080p] 07_combat_action_1080p.png -> calls={info['calls']}, tris={info['triangles']}")

        # 8. Real Gameplay Video Sequence (64 real rendered WebGL 2 frames @ 1280x720 -> 12 fps = 5.3s smooth clip)
        if record_video:
            print("Gravando sequência real de gameplay (movimentação articulada + capa + combate)...")
            page.set_viewport_size({"width": 1280, "height": 720})
            page.evaluate("""() => {
                const g = window.__ORDEM_DO_SABER__;
                g.rendererManager.renderer.setSize(1280, 720);
                g.rendererManager.camera.aspect = 1280 / 720;
                g.rendererManager.camera.updateProjectionMatrix();
                const hud = document.getElementById('hud-root');
                if (hud) hud.style.display = '';
            }""")
            # Clear old frames
            for old in os.listdir(FRAMES_DIR):
                os.remove(os.path.join(FRAMES_DIR, old))

            total_frames = 60
            for idx in range(total_frames):
                t = idx / float(total_frames)
                # Phase A (0..32): Warrior walks/runs north down the sunlit cobblestone street toward the enemy
                # Phase B (32..48): Warrior executes AttackLight & AttackHeavy slashes in combat
                # Phase C (48..60): Warrior raises shield in Block and turns toward Taverna do Saber
                page.evaluate(
                    """([idx, total]) => {
                        const g = window.__ORDEM_DO_SABER__;
                        const dt = 0.0833;
                        if (idx < 32) {
                            const frac = idx / 32.0;
                            const z = 12.0 - frac * 14.2;
                            const x = -1.3 + frac * 2.5;
                            g.player.root.position.set(x, 0, z);
                            g.player.root.rotation.y = Math.PI - 0.16;
                            g.player.playAnim(idx > 14 ? 'Run' : 'Walk', 0.08);
                            g.player.mixer.update(dt * 1.4);
                            g.rendererManager.camera.position.set(x - 0.5, 2.3, z + 4.4);
                            g.rendererManager.camera.lookAt(x + 0.3, 1.5, z - 8.0);
                        } else if (idx < 48) {
                            const phase = idx - 32;
                            g.player.root.position.set(1.2, 0, -2.2);
                            g.player.root.rotation.y = Math.PI * 0.78;
                            if (phase === 0) g.player.playAnim('AttackLight', 0.05);
                            if (phase === 8) g.player.playAnim('AttackHeavy', 0.05);
                            g.player.mixer.update(dt * 1.3);
                            const angle = phase * 0.04;
                            g.rendererManager.camera.position.set(-1.6 + Math.sin(angle)*1.2, 2.0, 0.8);
                            g.rendererManager.camera.lookAt(2.1, 1.25, -3.2);
                        } else {
                            const phase = idx - 48;
                            g.player.root.position.set(1.2, 0, -2.2);
                            g.player.root.rotation.y = Math.PI * 0.42;
                            if (phase === 0) g.player.playAnim('Block', 0.08);
                            g.player.mixer.update(dt);
                            g.rendererManager.camera.position.set(-1.8, 2.1, 1.5);
                            g.rendererManager.camera.lookAt(3.8, 1.7, 1.2);
                        }
                        g.village.update(dt * idx, dt);
                        g.atmosphere.update(dt * idx, dt);
                        g.player.root.updateMatrixWorld(true);
                        g.rendererManager.camera.updateMatrixWorld();
                    }""",
                    [idx, total_frames],
                )
                snap_canvas(os.path.join(FRAMES_DIR, f"frame_{idx:04d}.png"))

            mp4_path = os.path.join(ROOT, "docs", "audit", "v41_gameplay_720p.mp4")
            if shutil.which("ffmpeg"):
                subprocess.run(
                    [
                        "ffmpeg", "-y", "-framerate", "12",
                        "-i", os.path.join(FRAMES_DIR, "frame_%04d.png"),
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
                        mp4_path,
                    ],
                    check=True,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                report["video"] = {
                    "path": os.path.relpath(mp4_path, ROOT),
                    "frames": total_frames,
                    "fps": 12,
                    "sizeKB": os.path.getsize(mp4_path) // 1024,
                }
                print(f"  [OK VIDEO] {mp4_path} ({report['video']['sizeKB']} KB)")
            else:
                report["video"] = {"framesDir": FRAMES_DIR, "frames": total_frames, "note": "ffmpeg not installed"}

        browser.close()

    rep_path = os.path.join(OUT_DIR, "v41_protocol_metrics.json")
    with open(rep_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    print(f"Protocolo v4.1 concluído | Console errors: {len(console_errors)} | {rep_path}")


if __name__ == "__main__":
    run_capture(
        sys.argv[1] if len(sys.argv) > 1 else "http://localhost:5173",
        record_video=("--no-video" not in sys.argv),
    )
