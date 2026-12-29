"""
Automated Playwright visual audit & A/B benchmark script for A Ordem do Saber.
Captures deterministic, identical-camera WebGL2 screenshots and live telemetry
for Before vs. After visual comparison.

Usage:
  python3 tests/capture_visual_audit.py --phase before
  python3 tests/capture_visual_audit.py --phase after
"""
import argparse
import json
import os
import sys
import time
from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def capture(phase: str, url: str = "http://localhost:5173"):
    out_dir = os.path.join(ROOT, "docs", "audit", phase)
    os.makedirs(out_dir, exist_ok=True)

    console_errors = []
    metrics = {}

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
        page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
        page.on("pageerror", lambda err: console_errors.append(str(err)))

        def snap(filename: str):
            import base64
            page.evaluate("() => { window.__RESUME_RAF__(); }")
            page.wait_for_timeout(400)
            page.evaluate("() => { window.__CAPTURE_PAUSE__ = true; }")
            page.wait_for_timeout(120)
            data_url = page.evaluate("""() => {
                const g = window.__ORDEM_DO_SABER__;
                g.rendererManager.renderer.render(g.rendererManager.scene, g.rendererManager.camera);
                return document.getElementById('game-canvas').toDataURL('image/png');
            }""")
            b64 = data_url.split(",", 1)[1]
            with open(os.path.join(out_dir, filename), "wb") as f:
                f.write(base64.b64decode(b64))

        page.goto(url, wait_until="domcontentloaded", timeout=30000)
        page.wait_for_selector("#loading-screen.hidden", state="attached", timeout=45000)
        page.wait_for_timeout(900)

        # Capture Telemetry
        metrics["initial"] = page.evaluate("""() => {
            const g = window.__ORDEM_DO_SABER__;
            return g ? g.rendererManager.getTelemetry() : null;
        }""")

        # 1. Hero Village Street (default spawn + deterministic camera)
        page.evaluate("""() => {
            const g = window.__ORDEM_DO_SABER__;
            g.player.position.set(0, 0, 14);
            g.physics.teleportPlayer(g.player.position);
            g.player.facingYaw = Math.PI;
            g.player.root.position.set(0, 0, 14);
            g.player.root.rotation.y = Math.PI;
            g.cameraCtrl.yaw = Math.PI;
            g.cameraCtrl.pitch = 0.22;
            g.cameraCtrl.desiredDistance = 5.4;
        }""")
        snap("cam01_village_street.png")
        metrics["village"] = page.evaluate("() => window.__ORDEM_DO_SABER__.rendererManager.getTelemetry()")

        # 2. Warrior Close-Up (front 3/4 view)
        page.evaluate("""() => {
            const g = window.__ORDEM_DO_SABER__;
            g.cameraCtrl.setPreset('DIALOGUE',
                g.player.position.clone().add({x: 1.15, y: 1.55, z: -2.55}),
                g.player.position.clone().add({x: 0, y: 1.15, z: 0})
            );
        }""")
        snap("cam02_warrior_closeup.png")

        # 3. North Gate Approach
        page.evaluate("""() => {
            const g = window.__ORDEM_DO_SABER__;
            g.player.position.set(0, 0, -14.5);
            g.physics.teleportPlayer(g.player.position);
            g.player.root.position.set(0, 0, -14.5);
            g.player.facingYaw = Math.PI;
            g.player.root.rotation.y = Math.PI;
            g.cameraCtrl.setPreset('EXPLORATION');
            g.cameraCtrl.yaw = Math.PI;
            g.cameraCtrl.pitch = 0.18;
            g.cameraCtrl.desiredDistance = 5.2;
        }""")
        snap("cam03_gate_approach.png")
        metrics["gate"] = page.evaluate("() => window.__ORDEM_DO_SABER__.rendererManager.getTelemetry()")

        # 4. Tavern Interior + Mestre Aldric Dialogue
        page.evaluate("""() => {
            window.__ORDEM_DO_SABER__.enterTavern();
        }""")
        snap("cam04_tavern_interior.png")
        metrics["tavern"] = page.evaluate("() => window.__ORDEM_DO_SABER__.rendererManager.getTelemetry()")

        browser.close()

    report = {
        "phase": phase,
        "resolution": "1280x720",
        "consoleErrors": console_errors,
        "metrics": metrics,
    }
    with open(os.path.join(out_dir, "metrics.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print("AUDIT COMPLETE:", json.dumps(report, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--phase", required=True, choices=["before", "after"])
    args = parser.parse_args()
    capture(args.phase)
