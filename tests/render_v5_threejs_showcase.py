"""
Etapa 3 — Captura Multiângulo Isolada no Three.js WebGL 2 (Frente | 3/4 | Costas)
para cada um dos 12 Hero Assets em assets/v5/, usando showcase.html + HDRI belfast_sunset_puresky_1k.hdr.
"""
import base64
import os
import sys
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT_DIR = os.path.join(ROOT, "docs", "audit", "v5_isolated", "threejs")
SHEET_DIR = os.path.join(ROOT, "docs", "audit", "v5_isolated", "sheets")
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(SHEET_DIR, exist_ok=True)

ASSETS = [
    ("01_protagonista_v5.glb", "01_protagonista"),
    ("02_espada_escudo_v5.glb", "02_espada_escudo"),
    ("03_taverneiro_v5.glb", "03_taverneiro"),
    ("04_sentinela_v5.glb", "04_sentinela"),
    ("05_casa_medieval_v5.glb", "05_casa_medieval"),
    ("06_taverna_saber_v5.glb", "06_taverna_saber"),
    ("07_portao_medieval_v5.glb", "07_portao_medieval"),
    ("08_castelo_cidadela_v5.glb", "08_castelo_cidadela"),
    ("09_pinheiro_naturalista_v5.glb", "09_pinheiro_naturalista"),
    ("10_terreno_montanhoso_v5.glb", "10_terreno_montanhoso"),
    ("11_pavimento_paralelepipedos_v5.glb", "11_pavimento_paralelepipedos"),
    ("12_vegetacao_complementar_v5.glb", "12_vegetacao_complementar"),
]


def run(base_url: str = "http://localhost:5173"):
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
        page = browser.new_context(viewport={"width": 640, "height": 480}, device_scale_factor=1).new_page()
        page.goto(f"{base_url}/showcase.html", wait_until="domcontentloaded", timeout=30000)
        page.wait_for_function("() => Boolean(window.__SHOWCASE__)", timeout=30000)

        for glb, tag in ASSETS:
            views = page.evaluate("async (u) => await window.__SHOWCASE__.renderAsset(u)", f"/assets/v5/{glb}")
            imgs = []
            for k in ("front", "three_quarter", "back"):
                p_out = os.path.join(OUT_DIR, f"{tag}_{k}.png")
                with open(p_out, "wb") as f:
                    f.write(base64.b64decode(views[k].split(",", 1)[1]))
                imgs.append(Image.open(p_out))
            w, h = imgs[0].size
            sheet = Image.new("RGB", (w * 3, h + 34), (16, 20, 28))
            d = ImageDraw.Draw(sheet)
            for i, (im, lbl) in enumerate(zip(imgs, ["FRENTE", "3/4 PERSPECTIVA", "COSTAS"])):
                sheet.paste(im, (i * w, 34))
                d.text((i * w + 14, 10), f"{tag.upper()} — {lbl} (THREE.JS WEBGL 2 + HDRI)", fill=(6, 210, 210))
            sheet.save(os.path.join(SHEET_DIR, f"{tag}_threejs_sheet.png"))
            print(f"  [THREE.JS OK] {tag}", flush=True)
        browser.close()
    print("=== VITRINE THREE.JS (12 ASSETS) CONCLUÍDA ===", flush=True)


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "http://localhost:5173")
