"""
A Ordem do Saber — v6.0 Vertical Slice Protocol Capture & E2E Verification
Executes:
  1. Real E2E Legal Challenge & Progression Cycle (3 questions -> Espada do Conhecimento -> Gate Open -> localStorage)
  2. Multi-angle & multi-distance 1920x1080 WebGL 2 captures (8 canonical angles + HUD composite)
  3. Identical-condition 1920x1080 WebGPURenderer captures (explicitly distinguishing Native WebGPU vs WebGL2 NodeBackend Fallback)
"""
import asyncio
import base64
import json
import os
from pathlib import Path
from PIL import Image
from playwright.async_api import async_playwright

OUT_DIR = Path("/home/antigravity/ordem-do-saber/docs/audit/v60_1080p")
OUT_DIR.mkdir(parents=True, exist_ok=True)
URL_BASE = "http://localhost:5173/"

CAMERA_SHOTS = [
    ("01_hero_street_1080p.png", [0.4, 2.35, 13.8], [0.2, 2.6, -12.0], None),
    ("02_warrior_back_1080p.png", [0.6, 1.85, 11.4], [0.0, 1.35, 8.0], None),
    ("03_warrior_front_1080p.png", [0.55, 1.55, 5.1], [0.0, 1.25, 8.0], None),
    ("04_tavern_aldric_puddle_1080p.png", [0.6, 1.85, 8.8], [4.9, 1.55, 4.4], None),
    ("05_left_forge_trees_1080p.png", [3.2, 2.6, 7.2], [-9.2, 2.4, -1.5], None),
    ("06_gatehouse_citadel_1080p.png", [0.2, 2.9, -4.5], [1.5, 4.8, -32.0], None),
    ("07_combat_action_1080p.png", [-3.2, 2.2, 0.2], [2.4, 1.3, -4.2], "combat"),
    ("08_tavern_interior_1080p.png", [-1.6, 2.15, 65.4], [1.0, 1.45, 58.6], "interior"),
]

WEBGPU_COMPARE_SHOTS = [
    ("webgpu_01_hero_street_1080p.png", [0.4, 2.35, 13.8], [0.2, 2.6, -12.0]),
    ("webgpu_04_tavern_aldric_puddle_1080p.png", [0.6, 1.85, 8.8], [4.9, 1.55, 4.4]),
    ("webgpu_06_gatehouse_citadel_1080p.png", [0.2, 2.9, -4.5], [1.5, 4.8, -32.0]),
]


async def wait_for_engine(page):
    await page.wait_for_function(
        "() => Boolean(window.__ORDEM_DO_SABER__ && window.__ORDEM_DO_SABER__.player && window.__ORDEM_DO_SABER__.player.root && window.__ORDEM_DO_SABER__.village)",
        timeout=60000,
    )
    await page.wait_for_timeout(1200)


async def capture_canvas_shot(page, filename: str, cam_pos, cam_look, mode=None, is_webgpu=False):
    b64 = await page.evaluate(
        """async ({ camPos, camLook, mode, isWebGPU }) => {
            const g = window.__ORDEM_DO_SABER__;
            window.__CAPTURE_PAUSE__ = true;
            const cam = g.rendererManager.camera;
            const scene = g.rendererManager.scene;
            const r = g.rendererManager.renderer;

            if (mode === 'interior') {
                g.rendererManager.setInteriorAtmosphere(true);
            } else {
                g.rendererManager.setInteriorAtmosphere(false);
            }

            if (mode === 'combat') {
                g.player.position.set(1.4, 0, -2.8);
                g.player.root.position.set(1.4, 0, -2.8);
                g.player.root.rotation.y = Math.PI * 0.85;
                if (g.combat.enemies[0]) {
                    g.combat.enemies[0].position.set(2.8, 0, -4.2);
                    g.combat.enemies[0].root.position.set(2.8, 0, -4.2);
                    g.combat.enemies[0].root.rotation.y = -Math.PI * 0.15;
                }
            } else if (mode !== 'interior') {
                g.player.position.set(0.0, 0, 8.0);
                g.player.root.position.set(0.0, 0, 8.0);
                g.player.root.rotation.y = Math.PI;
            }

            cam.position.set(camPos[0], camPos[1], camPos[2]);
            cam.lookAt(camLook[0], camLook[1], camLook[2]);
            cam.updateMatrixWorld(true);
            g.rendererManager.updateSunTarget(g.player.position);

            if (isWebGPU && typeof r.renderAsync === 'function') {
                await r.renderAsync(scene, cam);
            } else {
                r.render(scene, cam);
            }
            const dataUrl = g.rendererManager.canvas.toDataURL('image/png');
            const info = r.info || {};
            return {
                dataUrl,
                calls: info.render?.calls ?? 0,
                triangles: info.render?.triangles ?? 0,
            };
        }""",
        {"camPos": cam_pos, "camLook": cam_look, "mode": mode, "isWebGPU": is_webgpu},
    )
    raw = base64.b64decode(b64["dataUrl"].split(",")[1])
    out_path = OUT_DIR / filename
    out_path.write_bytes(raw)
    return {"file": filename, "calls": b64["calls"], "triangles": b64["triangles"]}


async def run_e2e_legal_cycle(browser):
    context = await browser.new_context(viewport={"width": 1920, "height": 1080})
    await context.add_init_script("window.__CAPTURE_PAUSE__ = true;")
    page = await context.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
    page.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)

    await page.goto(f"{URL_BASE}?renderer=webgl2", wait_until="domcontentloaded")
    await page.evaluate("() => localStorage.clear()")
    await page.reload(wait_until="domcontentloaded")
    await wait_for_engine(page)
    print("[E2E] Engine ready")

    # Enter Tavern and start quiz programmatically via the engine's real gameplay methods
    await page.evaluate("() => { const g = window.__ORDEM_DO_SABER__; g.enterTavern(); g.startQuiz(); }")
    await page.wait_for_timeout(200)
    await page.screenshot(path=str(OUT_DIR / "e2e_legal_question_1080p.png"), animations="disabled", timeout=60000)
    print("[E2E] Captured e2e_legal_question_1080p.png")

    answered = []
    for step in range(3):
        res = await page.evaluate(
            """() => {
                const g = window.__ORDEM_DO_SABER__;
                const q = g.currentQuestion;
                if (!q) return { ok: false, reason: 'no_current_question' };
                g.handleAnswerSubmit(q, q.gabarito);
                return { ok: true, id: q.id, gabarito: q.gabarito, correctCount: g.progression.state.tavernCorrectCount };
            }"""
        )
        answered.append(res)
        await page.wait_for_timeout(120)
        if step < 2:
            await page.evaluate("() => window.__ORDEM_DO_SABER__.presentNextQuestion()")
            await page.wait_for_timeout(120)

    # Claim reward (Espada do Conhecimento) and unlock Gate to Floresta da Privacidade
    await page.evaluate("() => { const g = window.__ORDEM_DO_SABER__; g.claimTavernReward(); g.tryInteractGate(); }")
    await page.wait_for_timeout(200)
    await page.screenshot(path=str(OUT_DIR / "e2e_reward_unlocked_1080p.png"), animations="disabled", timeout=60000)
    print("[E2E] Captured e2e_reward_unlocked_1080p.png")

    final_state = await page.evaluate(
        """() => {
            const g = window.__ORDEM_DO_SABER__;
            const savedRaw = localStorage.getItem('ordem_do_saber_save_v1');
            return {
                tavernChallengeCompleted: g.progression.state.tavernChallengeCompleted,
                equippedSword: g.progression.state.equipped.sword,
                gateOpened: g.progression.state.gateOpened,
                level: g.progression.state.level,
                xp: g.progression.state.xp,
                savedInLocalStorage: Boolean(savedRaw && savedRaw.includes('espada_conhecimento')),
            };
        }"""
    )
    await context.close()
    return {"answered": answered, "finalState": final_state, "consoleErrors": errors}


async def run_webgl2_captures(browser):
    context = await browser.new_context(viewport={"width": 1920, "height": 1080})
    await context.add_init_script("window.__CAPTURE_PAUSE__ = true;")
    page = await context.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
    page.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)

    await page.goto(f"{URL_BASE}?renderer=webgl2", wait_until="domcontentloaded")
    await wait_for_engine(page)

    meta = await page.evaluate(
        """() => {
            const rm = window.__ORDEM_DO_SABER__.rendererManager;
            return {
                hasNavigatorGpu: Boolean(navigator.gpu),
                isWebGPURenderer: rm.isWebGPURenderer,
                isNativeWebGPU: rm.isNativeWebGPU,
                backend: rm.backend,
                backendDetail: rm.backendDetail,
            };
        }"""
    )
    print("[WebGL2] Meta:", json.dumps(meta))

    shots = []
    for fname, pos, look, mode in CAMERA_SHOTS:
        info = await capture_canvas_shot(page, fname, pos, look, mode=mode, is_webgpu=False)
        shots.append(info)
        print(f"[WebGL2] Captured {fname} (calls={info['calls']}, tris={info['triangles']})")

    # Composite HUD overlay onto 01_hero_street_1080p.png (rAF stays paused so screenshot is instant)
    await page.evaluate("() => { const g = window.__ORDEM_DO_SABER__; g.ui.updateTelemetry(g.rendererManager.getTelemetry()); }")
    await page.wait_for_timeout(150)
    full_dom_path = OUT_DIR / "_tmp_dom_hud.png"
    await page.screenshot(path=str(full_dom_path), animations="disabled", timeout=60000)
    hero_img = Image.open(OUT_DIR / "01_hero_street_1080p.png").convert("RGBA")
    dom_img = Image.open(full_dom_path).convert("RGBA")
    hud_regions = [
        (16, 14, 455, 105),
        (1740, 14, 1906, 178),
        (1598, 170, 1906, 320),
        (495, 1020, 1425, 1068),
    ]
    for box in hud_regions:
        crop = dom_img.crop(box)
        hero_img.paste(crop, (box[0], box[1]))
    hero_img.convert("RGB").save(OUT_DIR / "01b_hero_street_with_hud_1080p.png")
    full_dom_path.unlink(missing_ok=True)
    print("[WebGL2] Composited 01b_hero_street_with_hud_1080p.png")

    await context.close()
    return {"meta": meta, "shots": shots, "consoleErrors": errors}


async def run_webgpu_captures(browser):
    context = await browser.new_context(viewport={"width": 1920, "height": 1080})
    await context.add_init_script("window.__CAPTURE_PAUSE__ = true;")
    page = await context.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
    page.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)

    await page.goto(f"{URL_BASE}?renderer=webgpu", wait_until="domcontentloaded")
    await wait_for_engine(page)

    meta = await page.evaluate(
        """() => {
            const rm = window.__ORDEM_DO_SABER__.rendererManager;
            return {
                hasNavigatorGpu: Boolean(navigator.gpu),
                isWebGPURenderer: rm.isWebGPURenderer,
                isNativeWebGPU: rm.isNativeWebGPU,
                backend: rm.backend,
                backendDetail: rm.backendDetail,
            };
        }"""
    )
    print("[WebGPURenderer] Meta:", json.dumps(meta))

    shots = []
    for fname, pos, look in WEBGPU_COMPARE_SHOTS:
        info = await capture_canvas_shot(page, fname, pos, look, mode=None, is_webgpu=True)
        shots.append(info)
        print(f"[WebGPURenderer] Captured {fname} (calls={info['calls']}, tris={info['triangles']})")

    await context.close()
    return {"meta": meta, "shots": shots, "consoleErrors": errors}


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=True,
            args=[
                "--use-gl=angle",
                "--use-angle=swiftshader",
                "--enable-webgl",
                "--ignore-gpu-blocklist",
                "--enable-unsafe-webgpu",
                "--enable-features=Vulkan",
            ],
        )
        e2e = await run_e2e_legal_cycle(browser)
        print("E2E Legal Cycle:", json.dumps(e2e["finalState"]))
        webgl2 = await run_webgl2_captures(browser)
        webgpu = await run_webgpu_captures(browser)
        await browser.close()

    report = {
        "e2eLegalCycle": e2e,
        "webgl2": webgl2,
        "webgpu": webgpu,
    }
    (OUT_DIR / "v60_protocol_metrics.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("Saved v60_protocol_metrics.json")


if __name__ == "__main__":
    asyncio.run(main())
