"""
Protocolo de Qualidade Visual e Aceitação Gráfica — Suite Automatizada Playwright.
Executa medições reproduzíveis e coleta evidências reais WebGL 2 para:
  - Seção 4: Modo de diagnóstico (Normais e UVs)
  - Seção 5: A/B Iluminação Global (Afterlight ON vs OFF), histograma de exposição e 3 transições Ext <-> Int
  - Seção 8: Biomecânica (desvio mão-empunhadura em metros nas 7 poses)
  - Seção 10: Conjunto fixo de 8 enquadramentos obrigatórios
  - Seção 11: Auditoria de HUD em 1280x720, 1920x1080 e 2560x1440 (sem cortes ou elementos fora da tela)
"""
import base64
import json
import os
import sys
from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT_DIR = os.path.join(ROOT, "docs", "audit", "v3")
os.makedirs(OUT_DIR, exist_ok=True)


def analyze_png_histogram(png_path: str):
    """Computes luminance histogram stats using Pillow if available, else returns None."""
    try:
        from PIL import Image
        import numpy as np

        img = Image.open(png_path).convert("RGB")
        arr = np.asarray(img, dtype=np.float32)
        lum = 0.2126 * arr[:, :, 0] + 0.7152 * arr[:, :, 1] + 0.0722 * arr[:, :, 2]
        return {
            "meanLuminance": round(float(lum.mean()), 2),
            "stdLuminance": round(float(lum.std()), 2),
            "p05Luminance": round(float(np.percentile(lum, 5)), 2),
            "p95Luminance": round(float(np.percentile(lum, 95)), 2),
            "clippedHighlightsPct": round(float((lum >= 250).mean() * 100.0), 3),
            "crushedShadowsPct": round(float((lum <= 5).mean() * 100.0), 3),
        }
    except Exception as e:
        return {"error": str(e)}


def run_protocol(url: str = "http://localhost:5173"):
    console_errors = []
    report = {
        "url": url,
        "resolution": "1280x720",
        "consoleErrors": console_errors,
        "frames": {},
        "giAB": {},
        "transitions": [],
        "biomechanics": {},
        "hudMultiRes": {},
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
            data_url = page.evaluate("""() => {
                window.__CAPTURE_PAUSE__ = true;
                const g = window.__ORDEM_DO_SABER__;
                g.rendererManager.renderer.render(g.rendererManager.scene, g.rendererManager.camera);
                return document.getElementById('game-canvas').toDataURL('image/png');
            }""")
            out_path = os.path.join(OUT_DIR, filename)
            with open(out_path, "wb") as f:
                f.write(base64.b64decode(data_url.split(",", 1)[1]))
            return out_path

        def set_cam(cam_pos, look_pos):
            page.evaluate(
                """([cp, lp]) => {
                    const g = window.__ORDEM_DO_SABER__;
                    const THREE = g.player.position.constructor;
                    g.cameraCtrl.setPreset('DIALOGUE',
                        new THREE(cp[0], cp[1], cp[2]),
                        new THREE(lp[0], lp[1], lp[2]),
                        true
                    );
                }""",
                [cam_pos, look_pos],
            )

        page.goto(url, wait_until="domcontentloaded", timeout=30000)
        page.wait_for_selector("#loading-screen.hidden", state="attached", timeout=45000)
        page.wait_for_timeout(600)

        # --- SECTION 10: 8 Mandatory Fixed Camera Enquadramentos ---
        # Position player in street for hero shots
        page.evaluate("""() => {
            const g = window.__ORDEM_DO_SABER__;
            g.player.position.set(0, 0, 12);
            g.physics.teleportPlayer(g.player.position);
            g.player.root.position.set(0, 0, 12);
            g.player.facingYaw = Math.PI;
            g.player.root.rotation.y = Math.PI;
        }""")

        frames_spec = [
            ("01_vista_geral_aldeia.png", [0.0, 11.5, 29.0], [0.0, 2.0, -6.0]),
            ("02_rua_principal.png", [0.4, 2.4, 17.4], [0.0, 1.5, 2.0]),
            ("03_fachada_taverna.png", [3.5, 3.2, 6.2], [-12.0, 3.2, 5.8]),
            ("05_personagem_primeiro_plano.png", [1.3, 1.55, 9.6], [0.0, 1.15, 12.0]),
            ("06_area_combate.png", [5.2, 3.0, -2.0], [0.0, 1.3, -11.0]),
            ("07_paisagem_natural.png", [-12.0, 4.5, -18.0], [-18.0, 3.5, -34.0]),
            ("08_portao_proxima_regiao.png", [0.0, 3.4, -13.0], [0.0, 3.2, -24.5]),
        ]
        for fname, cp, lp in frames_spec:
            set_cam(cp, lp)
            p_out = snap_canvas(fname)
            telem = page.evaluate("() => window.__ORDEM_DO_SABER__.rendererManager.getTelemetry()")
            report["frames"][fname] = {
                "telemetry": telem,
                "histogram": analyze_png_histogram(p_out),
            }

        # Frame 4: Interior da Taverna
        page.evaluate("() => window.__ORDEM_DO_SABER__.enterTavern()")
        p_tav = snap_canvas("04_interior_taverna.png")
        report["frames"]["04_interior_taverna.png"] = {
            "telemetry": page.evaluate("() => window.__ORDEM_DO_SABER__.rendererManager.getTelemetry()"),
            "histogram": analyze_png_histogram(p_tav),
        }

        # --- SECTION 5: 3 Exterior <-> Interior Transitions ---
        for i in range(3):
            page.evaluate("() => window.__ORDEM_DO_SABER__.exitTavern()")
            ext_vis = page.evaluate("() => ({ village: window.__ORDEM_DO_SABER__.village.group.visible, tavern: window.__ORDEM_DO_SABER__.tavern.group.visible })")
            page.evaluate("() => window.__ORDEM_DO_SABER__.enterTavern()")
            int_vis = page.evaluate("() => ({ village: window.__ORDEM_DO_SABER__.village.group.visible, tavern: window.__ORDEM_DO_SABER__.tavern.group.visible })")
            report["transitions"].append({"cycle": i + 1, "exterior": ext_vis, "interior": int_vis})
        page.evaluate("() => window.__ORDEM_DO_SABER__.exitTavern()")

        # --- SECTION 5: GI A/B Test (Afterlight ON vs OFF on Tavern Facade) ---
        set_cam([3.5, 3.2, 6.2], [-12.0, 3.2, 5.8])
        page.evaluate("() => window.__ORDEM_DO_SABER__.setVisualOptions({ afterlightGI: true })")
        p_on = snap_canvas("09_gi_on.png")
        telem_on = page.evaluate("() => window.__ORDEM_DO_SABER__.rendererManager.getTelemetry()")

        page.evaluate("() => window.__ORDEM_DO_SABER__.setVisualOptions({ afterlightGI: false })")
        p_off = snap_canvas("10_gi_off.png")
        telem_off = page.evaluate("() => window.__ORDEM_DO_SABER__.rendererManager.getTelemetry()")
        page.evaluate("() => window.__ORDEM_DO_SABER__.setVisualOptions({ afterlightGI: true })")

        report["giAB"] = {
            "on": {"telemetry": telem_on, "histogram": analyze_png_histogram(p_on)},
            "off": {"telemetry": telem_off, "histogram": analyze_png_histogram(p_off)},
        }

        # --- SECTION 4: PBR Diagnostic Captures (Normals & UV) ---
        page.evaluate("() => window.__ORDEM_DO_SABER__.setDiagnosticMode('normals')")
        snap_canvas("11_diag_normals.png")
        page.evaluate("() => window.__ORDEM_DO_SABER__.setDiagnosticMode('uv')")
        snap_canvas("12_diag_uv.png")
        page.evaluate("() => window.__ORDEM_DO_SABER__.setDiagnosticMode('none')")

        # --- SECTION 8: Biomechanics (Hand-to-Sword-Hilt World Distance across 7 poses + Foot Sliding) ---
        poses = ["Idle", "Walk", "Run", "AttackLight", "Block", "Dodge", "Interact"]
        for pose in poses:
            dist = page.evaluate(
                """(pose) => {
                    const g = window.__ORDEM_DO_SABER__;
                    g.player.playAnim(pose, 0.01);
                    g.player.root.updateMatrixWorld(true);
                    const hand = g.player.root.getObjectByName('mixamorigRightHand') || g.player.root.getObjectByName('mixamorig:RightHand') || g.player.root.getObjectByName('Hand_R');
                    const sword = g.player.root.getObjectByName('espada_iniciacao') || g.player.root.getObjectByName('espada_conhecimento');
                    if (!hand || !sword) return null;
                    const hp = hand.getWorldPosition(g.player.position.clone());
                    const sp = sword.getWorldPosition(g.player.position.clone());
                    return Number((hp.distanceTo(sp) * 100).toFixed(2)); // cm
                }""",
                pose,
            )
            report["biomechanics"][pose] = {"handToHiltCm": dist}

        # Measure Foot Sliding during stance phase in Walk (real world-space XZ delta while foot y <= 0.14m)
        foot_slide = page.evaluate("""() => {
            const g = window.__ORDEM_DO_SABER__;
            g.player.playAnim('Walk', 0.01, 1.0);
            const foot = g.player.root.getObjectByName('mixamorigLeftFoot') || g.player.root.getObjectByName('mixamorig:LeftFoot') || g.player.root.getObjectByName('Foot_L');
            if (!foot) return { error: 'Foot bone not found' };
            const dt = 1 / 60;
            const walkSpeed = 1.45; // m/s matched to Mixamo Walk stride
            let prevPos = null;
            const stanceSlidesCm = [];
            for (let f = 0; f < 40; f++) {
                g.player.root.position.z -= walkSpeed * dt;
                g.player.mixer.update(dt);
                g.player.root.updateMatrixWorld(true);
                const wp = foot.getWorldPosition(g.player.position.clone());
                if (wp.y <= 0.14) {
                    if (prevPos) {
                        const dx = wp.x - prevPos.x;
                        const dz = wp.z - prevPos.z;
                        stanceSlidesCm.push(Math.hypot(dx, dz) * 100);
                    }
                    prevPos = wp.clone();
                } else {
                    prevPos = null;
                }
            }
            if (stanceSlidesCm.length === 0) return { samples: 0, meanSlideCm: 0, maxSlideCm: 0 };
            const mean = stanceSlidesCm.reduce((a, b) => a + b, 0) / stanceSlidesCm.length;
            const under3cmPct = (stanceSlidesCm.filter((v) => v < 3.0).length / stanceSlidesCm.length) * 100;
            return {
                samples: stanceSlidesCm.length,
                meanSlideCm: Number(mean.toFixed(2)),
                maxSlideCm: Number(Math.max(...stanceSlidesCm).toFixed(2)),
                under3cmPct: Number(under3cmPct.toFixed(1)),
            };
        }""")
        report["biomechanics"]["footSlideWalk"] = foot_slide

        # --- SECTION 11: Multi-Resolution HUD Layout Audit (1280x720, 1920x1080, 2560x1440) ---
        for w, h in [(1280, 720), (1920, 1080), (2560, 1440)]:
            page.set_viewport_size({"width": w, "height": h})
            page.wait_for_timeout(120)
            hud_check = page.evaluate("""() => {
                const vw = window.innerWidth;
                const vh = window.innerHeight;
                const selectors = ['.hud-top-left', '.hud-top-right', '.hud-controls-bar', '.minimap-frame', '.hud-objective-card'];
                const issues = [];
                const boxes = {};
                for (const sel of selectors) {
                    const el = document.querySelector(sel);
                    if (!el) { issues.push('Missing ' + sel); continue; }
                    const r = el.getBoundingClientRect();
                    boxes[sel] = { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) };
                    if (r.left < 0 || r.top < 0 || r.right > vw + 1 || r.bottom > vh + 1) {
                        issues.push(sel + ' out of viewport bounds');
                    }
                    if (el.scrollWidth > el.clientWidth + 2) {
                        issues.push(sel + ' horizontal text/content overflow');
                    }
                }
                return { viewport: vw + 'x' + vh, issues, boxes };
            }""")
            report["hudMultiRes"][f"{w}x{h}"] = hud_check

        browser.close()

    out_json = os.path.join(OUT_DIR, "protocol_results.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print("PROTOCOL COMPLETE:", out_json)
    print("Console errors:", len(console_errors))
    print("GI A/B:", json.dumps(report["giAB"], indent=2))
    print("Biomechanics (cm):", json.dumps(report["biomechanics"]))
    print("HUD Multi-Res issues:", {k: v["issues"] for k, v in report["hudMultiRes"].items()})


if __name__ == "__main__":
    run_protocol()
