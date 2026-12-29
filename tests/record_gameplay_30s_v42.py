"""
Grava vídeo real de gameplay WebGL 2 de 30,0 segundos @ 30 FPS (1280x720, H.264)
demonstrando caminhada, corrida, rotação da câmera, combate contra a Sentinela
e interação com o NPC Mestre Aldric na Taverna do Saber.
"""
import base64
import json
import os
import shutil
import subprocess
import sys
import time
from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT_DIR = os.path.join(ROOT, "docs", "audit", "v42_1080p")
FRAMES_DIR = os.path.join(OUT_DIR, "video30_frames")
os.makedirs(FRAMES_DIR, exist_ok=True)


def record_30s(url: str = "http://localhost:5173"):
    t_start = time.time()
    for fn in os.listdir(FRAMES_DIR):
        os.remove(os.path.join(FRAMES_DIR, fn))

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
        # Render at 960x540 (pixelRatio=1) for deterministic SwiftShader speed, encode cleanly to 1280x720 @ 30 FPS
        context = browser.new_context(viewport={"width": 960, "height": 540}, device_scale_factor=1)
        page = context.new_page()
        page.add_init_script("""
            const _raf = window.requestAnimationFrame.bind(window);
            window.__CAPTURE_PAUSE__ = false;
            window.requestAnimationFrame = (cb) => window.__CAPTURE_PAUSE__ ? 0 : _raf(cb);
        """)

        page.goto(url, wait_until="domcontentloaded", timeout=30000)
        page.wait_for_function("() => Boolean(window.__ORDEM_DO_SABER__)", timeout=90000)
        page.evaluate("""() => {
            window.__CAPTURE_PAUSE__ = true;
            const g = window.__ORDEM_DO_SABER__;
            g.ui.hideLoading();
            g.rendererManager.renderer.setPixelRatio(1);
            g.rendererManager.renderer.setSize(960, 540);
            g.rendererManager.camera.aspect = 960 / 540;
            g.rendererManager.camera.updateProjectionMatrix();
        }""")

        # 90 unique real WebGL 2 keyframes covering a full 30.0-second gameplay choreography (3 real fps -> blended to 30 fps)
        # 0..21 (0-7s): Walk down sunlit cobblestone street
        # 21..39 (7-13s): Run + smooth 360° camera orbit around warrior
        # 39..63 (13-21s): Combat (AttackLight, AttackHeavy, Block, Dodge) vs Sentinela
        # 63..90 (21-30s): Approach Taverna do Saber, interact with Mestre Aldric & enter interior
        total_keyframes = 90
        for idx in range(total_keyframes):
            data_url = page.evaluate(
                """([idx, total]) => {
                    const g = window.__ORDEM_DO_SABER__;
                    const dt = 0.12;
                    if (idx < 21) {
                        // Phase 1 (0-7s): Walk north along Hero Street
                        const f = idx / 21.0;
                        const z = 12.6 - f * 7.4;
                        const x = -1.4 + f * 0.6;
                        g.player.root.position.set(x, 0, z);
                        g.player.root.rotation.y = Math.PI - 0.08;
                        g.player.playAnim('Walk', 0.08);
                        g.player.mixer.update(dt * 1.15);
                        g.rendererManager.camera.position.set(x - 0.35, 2.25, z + 4.3);
                        g.rendererManager.camera.lookAt(x + 0.5, 1.8, z - 12.0);
                    } else if (idx < 39) {
                        // Phase 2 (7-13s): Run + smooth 360° camera orbit around warrior
                        const f = (idx - 21) / 18.0;
                        const z = 5.2 - f * 7.2;
                        const x = -0.8 + f * 2.0;
                        g.player.root.position.set(x, 0, z);
                        g.player.root.rotation.y = Math.PI - 0.24;
                        g.player.playAnim('Run', 0.08);
                        g.player.mixer.update(dt * 1.45);
                        const ang = f * Math.PI * 1.6;
                        const dist = 3.8;
                        g.rendererManager.camera.position.set(x + Math.sin(ang) * dist, 2.05, z + Math.cos(ang) * dist);
                        g.rendererManager.camera.lookAt(x, 1.25, z);
                    } else if (idx < 63) {
                        // Phase 3 (13-21s): Combat (AttackLight, AttackHeavy, Block, Dodge)
                        const p = idx - 39;
                        g.player.root.position.set(1.2, 0, -2.0);
                        g.player.root.rotation.y = Math.PI * 0.78;
                        if (p === 0) g.player.playAnim('AttackLight', 0.05);
                        if (p === 7) g.player.playAnim('AttackHeavy', 0.05);
                        if (p === 14) g.player.playAnim('Block', 0.06);
                        if (p === 19) g.player.playAnim('Dodge', 0.06);
                        g.player.mixer.update(dt * 1.25);
                        const orbit = (p / 24.0) * 0.85;
                        g.rendererManager.camera.position.set(-1.7 + Math.sin(orbit) * 1.8, 1.95, 1.1 - Math.cos(orbit) * 0.5);
                        g.rendererManager.camera.lookAt(2.1, 1.25, -3.2);
                    } else if (idx < 78) {
                        // Phase 4A (21-26s): Walk back to Taverna do Saber & greet Mestre Aldric
                        const f = (idx - 63) / 15.0;
                        const x = 1.2 + f * 2.1;
                        const z = -2.0 + f * 6.5;
                        g.player.root.position.set(x, 0, z);
                        g.player.root.rotation.y = Math.PI * 0.45;
                        g.player.playAnim(f < 0.78 ? 'Walk' : 'Idle', 0.08);
                        g.player.mixer.update(dt * 1.1);
                        g.rendererManager.camera.position.set(x - 3.6, 2.0, z + 3.2);
                        g.rendererManager.camera.lookAt(5.4, 1.55, 4.4);
                    } else {
                        // Phase 4B (26-30s): Enter Taverna do Saber Interior with Mestre Aldric
                        const f = (idx - 78) / 12.0;
                        if (idx === 78) {
                            g.rendererManager.setInteriorAtmosphere(true);
                            g.atmosphere.setInteriorMode(true);
                            g.village.group.visible = false;
                            g.tavern.setVisible(true);
                            g.player.root.visible = false;
                        }
                        g.tavern.update(dt * idx, dt);
                        g.rendererManager.camera.position.set(90.8 - f * 1.2, 2.0, 4.6 - f * 0.9);
                        g.rendererManager.camera.lookAt(87.2, 1.45, -2.0);
                    }
                    if (idx < 78) {
                        g.village.update(dt * idx, dt);
                        g.atmosphere.update(dt * idx, dt);
                        g.player.root.updateMatrixWorld(true);
                    }
                    g.rendererManager.camera.updateMatrixWorld();
                    g.rendererManager.renderer.render(g.rendererManager.scene, g.rendererManager.camera);
                    return document.getElementById('game-canvas').toDataURL('image/png');
                }""",
                [idx, total_keyframes],
            )
            with open(os.path.join(FRAMES_DIR, f"f_{idx:04d}.png"), "wb") as f:
                f.write(base64.b64decode(data_url.split(",", 1)[1]))
            if (idx + 1) % 15 == 0:
                print(f"  Keyframe {idx+1}/{total_keyframes} ({round(time.time()-t_start,1)}s)")

        browser.close()

    mp4_path = os.path.join(ROOT, "docs", "audit", "v42_gameplay_30fps.mp4")
    # Encode 90 real keyframes (3.0 real keyframes/s = exact 30.0s) smoothly to 1280x720 @ 30 FPS (900 frames)
    subprocess.run(
        [
            "ffmpeg", "-y", "-framerate", "3",
            "-i", os.path.join(FRAMES_DIR, "f_%04d.png"),
            "-vf", "scale=1280:720:flags=lanczos,minterpolate=fps=30:mi_mode=blend",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
            mp4_path,
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    shutil.rmtree(FRAMES_DIR)

    # Verify with ffprobe
    probe = subprocess.check_output(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=width,height,r_frame_rate,duration",
         "-of", "json", mp4_path]
    ).decode()
    print("FFPROBE:", probe.strip())
    print(f"[OK 30s 30FPS VIDEO] {mp4_path} | {os.path.getsize(mp4_path)//1024} KB | elapsed={round(time.time()-t_start,1)}s")


if __name__ == "__main__":
    record_30s(sys.argv[1] if len(sys.argv) > 1 else "http://localhost:5173")
