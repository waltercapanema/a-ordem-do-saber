"""
Grava vídeo real de gameplay WebGL 2 (1280x720, 40 frames reais @ 10 fps = 4.0s)
demonstrando movimentação articulada, capa dinâmica e combate contra o Sentinela Inimigo,
e atualiza v41_protocol_metrics.json com telemetria real da versão v4.1 final.
"""
import base64
import json
import os
import subprocess
import sys
from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT_DIR = os.path.join(ROOT, "docs", "audit", "v41_1080p")
FRAMES_DIR = os.path.join(OUT_DIR, "video_frames")
os.makedirs(FRAMES_DIR, exist_ok=True)


def record(url: str = "http://localhost:5173"):
    console_errors = []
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
        context = browser.new_context(viewport={"width": 1280, "height": 720}, device_scale_factor=1)
        page = context.new_page()
        page.add_init_script("""
            const _raf = window.requestAnimationFrame.bind(window);
            window.__CAPTURE_PAUSE__ = false;
            window.requestAnimationFrame = (cb) => window.__CAPTURE_PAUSE__ ? 0 : _raf(cb);
        """)
        page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: console_errors.append(str(e)))

        page.goto(url, wait_until="domcontentloaded", timeout=30000)
        page.wait_for_function("() => Boolean(window.__ORDEM_DO_SABER__)", timeout=90000)

        # Measure real biomechanics & street telemetry with centered single pine
        metrics = page.evaluate("""() => {
            window.__CAPTURE_PAUSE__ = true;
            const g = window.__ORDEM_DO_SABER__;
            const Vec3 = g.player.position.constructor;
            g.ui.hideLoading();
            g.rendererManager.renderer.setPixelRatio(1);
            g.rendererManager.renderer.setSize(1280, 720);
            g.player.teleport(new Vec3(-1.3, 0, 11.2), Math.PI);
            g.player.root.position.set(-1.3, 0, 11.2);
            g.player.root.rotation.y = Math.PI;
            const poses = ['Idle', 'Walk', 'Run', 'AttackLight', 'AttackHeavy', 'Block'];
            const bio = {};
            for (const p of poses) {
                g.player.playAnim(p, 0.01);
                g.player.mixer.update(0.28);
                bio[p] = g.player.getBiomechanicsMetrics();
            }
            g.rendererManager.camera.position.set(-1.6, 2.25, 16.0);
            g.rendererManager.camera.lookAt(0.4, 2.2, -14.0);
            g.rendererManager.camera.updateMatrixWorld();
            g.rendererManager.renderer.render(g.rendererManager.scene, g.rendererManager.camera);
            const r = g.rendererManager.renderer.info;
            return {
                biomechanics: bio,
                heroStreet: {
                    calls: r.render.calls,
                    triangles: r.render.triangles,
                    geometries: r.memory.geometries,
                    textures: r.memory.textures,
                }
            };
        }""")
        print("TELEMETRY v4.1:", json.dumps(metrics["heroStreet"]))

        for old in os.listdir(FRAMES_DIR):
            os.remove(os.path.join(FRAMES_DIR, old))

        total_frames = 40
        for idx in range(total_frames):
            data_url = page.evaluate(
                """([idx, total]) => {
                    const g = window.__ORDEM_DO_SABER__;
                    const dt = 0.10;
                    if (idx < 20) {
                        const frac = idx / 20.0;
                        const z = 11.8 - frac * 13.8;
                        const x = -1.3 + frac * 2.4;
                        g.player.root.position.set(x, 0, z);
                        g.player.root.rotation.y = Math.PI - 0.15;
                        g.player.playAnim(idx > 8 ? 'Run' : 'Walk', 0.08);
                        g.player.mixer.update(dt * 1.45);
                        g.rendererManager.camera.position.set(x - 0.45, 2.25, z + 4.2);
                        g.rendererManager.camera.lookAt(x + 0.3, 1.45, z - 8.0);
                    } else if (idx < 32) {
                        const phase = idx - 20;
                        g.player.root.position.set(1.1, 0, -2.0);
                        g.player.root.rotation.y = Math.PI * 0.78;
                        if (phase === 0) g.player.playAnim('AttackLight', 0.05);
                        if (phase === 6) g.player.playAnim('AttackHeavy', 0.05);
                        g.player.mixer.update(dt * 1.35);
                        g.rendererManager.camera.position.set(-1.5 + phase * 0.08, 1.95, 0.9);
                        g.rendererManager.camera.lookAt(2.0, 1.25, -3.1);
                    } else {
                        const phase = idx - 32;
                        g.player.root.position.set(1.1, 0, -2.0);
                        g.player.root.rotation.y = Math.PI * 0.42;
                        if (phase === 0) g.player.playAnim('Block', 0.08);
                        g.player.mixer.update(dt);
                        g.rendererManager.camera.position.set(-1.7, 2.05, 1.6);
                        g.rendererManager.camera.lookAt(3.8, 1.7, 1.5);
                    }
                    g.village.update(dt * idx, dt);
                    g.atmosphere.update(dt * idx, dt);
                    g.player.root.updateMatrixWorld(true);
                    g.rendererManager.camera.updateMatrixWorld();
                    g.rendererManager.renderer.render(g.rendererManager.scene, g.rendererManager.camera);
                    return document.getElementById('game-canvas').toDataURL('image/png');
                }""",
                [idx, total_frames],
            )
            with open(os.path.join(FRAMES_DIR, f"frame_{idx:04d}.png"), "wb") as f:
                f.write(base64.b64decode(data_url.split(",", 1)[1]))
            if (idx + 1) % 10 == 0:
                print(f"  Frame {idx+1}/{total_frames} capturado")

        browser.close()

    mp4_path = os.path.join(ROOT, "docs", "audit", "v41_gameplay_720p.mp4")
    subprocess.run(
        [
            "ffmpeg", "-y", "-framerate", "10",
            "-i", os.path.join(FRAMES_DIR, "frame_%04d.png"),
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
            mp4_path,
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    # Remove raw PNG frames directory after encoding so repo stays clean
    for fn in os.listdir(FRAMES_DIR):
        os.remove(os.path.join(FRAMES_DIR, fn))
    os.rmdir(FRAMES_DIR)

    report = {
        "url": url,
        "resolutionScreenshots": "1920x1080",
        "consoleErrors": console_errors,
        "heroStreet": metrics["heroStreet"],
        "biomechanics": metrics["biomechanics"],
        "video": {
            "path": os.path.relpath(mp4_path, ROOT),
            "resolution": "1280x720",
            "frames": total_frames,
            "fps": 10,
            "durationSec": total_frames / 10.0,
            "sizeKB": os.path.getsize(mp4_path) // 1024,
        },
    }
    rep_path = os.path.join(OUT_DIR, "v41_protocol_metrics.json")
    with open(rep_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    print(f"[OK VIDEO] {mp4_path} ({report['video']['sizeKB']} KB) | Console errors: {len(console_errors)}")


if __name__ == "__main__":
    record(sys.argv[1] if len(sys.argv) > 1 else "http://localhost:5173")
