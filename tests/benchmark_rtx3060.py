"""
Automated RTX 3060 Desktop Benchmark Runner (Protocol Section 12).
Runs 3 reproducible 60-second gameplay camera routes at 1920x1080 in the 'balanced' profile
on a desktop browser with hardware GPU acceleration, recording:
  - Hardware GPU renderer string (WEBGL_debug_renderer_info)
  - Browser version & graphics backend
  - Average FPS, frame time p50 / p95 / p99 (ms)
  - Draw calls, triangles, JS heap memory (when available), and load time.

Usage (on developer desktop machine with RTX 3060):
  1. npm run dev
  2. python3 tests/benchmark_rtx3060.py --runs 3 --duration 60 --profile balanced
"""
import argparse
import json
import math
import os
import time
from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def percentile(vals, pct):
    if not vals:
        return 0.0
    s = sorted(vals)
    k = (len(s) - 1) * (pct / 100.0)
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return s[int(k)]
    return s[f] * (c - k) + s[c] * (k - f)


def run_benchmark(url: str, runs: int, duration_s: int, profile: str):
    results = []
    with sync_playwright() as p:
        # Launches hardware-accelerated Chromium on developer desktop
        browser = p.chromium.launch(headless=False, args=["--start-maximized"])
        context = browser.new_context(viewport={"width": 1920, "height": 1080})
        page = context.new_page()

        t0 = time.perf_counter()
        page.goto(url, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_selector("#loading-screen.hidden", state="attached", timeout=60000)
        load_ms = round((time.perf_counter() - t0) * 1000, 1)

        env_info = page.evaluate("""() => {
            const g = window.__ORDEM_DO_SABER__;
            const gl = g.rendererManager.renderer.getContext();
            const dbg = gl.getExtension('WEBGL_debug_renderer_info');
            return {
                userAgent: navigator.userAgent,
                gpuVendor: dbg ? gl.getParameter(dbg.UNMASKED_VENDOR_WEBGL) : 'unknown',
                gpuRenderer: dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : 'unknown',
                backend: g.rendererManager.backend,
            };
        }""")

        page.evaluate("(prof) => window.__ORDEM_DO_SABER__.setVisualOptions({ profile: prof })", profile)
        print(f"Warmup 5s on {env_info['gpuRenderer']} ({profile} @ 1920x1080)...")
        page.wait_for_timeout(5000)

        for r in range(1, runs + 1):
            print(f"Running benchmark {r}/{runs} ({duration_s}s)...")
            run_data = page.evaluate(
                """async (durMs) => {
                    const g = window.__ORDEM_DO_SABER__;
                    const frameTimes = [];
                    const dcs = [];
                    const tris = [];
                    let last = performance.now();
                    const start = last;
                    return await new Promise((resolve) => {
                        function step(now) {
                            const dt = now - last;
                            last = now;
                            if (dt > 0 && dt < 500) frameTimes.push(dt);
                            const t = g.rendererManager.getTelemetry();
                            dcs.push(t.drawCalls);
                            tris.push(t.triangles);
                            // Reproducible smooth village patrol camera sweep
                            const u = (now - start) / durMs;
                            const z = 18 - u * 34;
                            g.player.position.set(Math.sin(u * Math.PI * 2) * 2.5, 0, z);
                            g.physics.teleportPlayer(g.player.position);
                            if (now - start >= durMs) {
                                const mem = performance.memory ? Math.round(performance.memory.usedJSHeapSize / 1048576) : null;
                                resolve({ frameTimes, dcs, tris, jsHeapMB: mem });
                            } else {
                                requestAnimationFrame(step);
                            }
                        }
                        requestAnimationFrame(step);
                    });
                }""",
                duration_s * 1000,
            )
            fts = run_data["frameTimes"]
            avg_ft = sum(fts) / max(1, len(fts))
            results.append({
                "run": r,
                "frames": len(fts),
                "avgFps": round(1000.0 / max(0.1, avg_ft), 1),
                "p50Ms": round(percentile(fts, 50), 2),
                "p95Ms": round(percentile(fts, 95), 2),
                "p99Ms": round(percentile(fts, 99), 2),
                "avgDrawCalls": round(sum(run_data["dcs"]) / max(1, len(run_data["dcs"]))),
                "avgTriangles": round(sum(run_data["tris"]) / max(1, len(run_data["tris"]))),
                "jsHeapMB": run_data["jsHeapMB"],
            })

        browser.close()

    out = {
        "resolution": "1920x1080",
        "profile": profile,
        "loadTimeMs": load_ms,
        "environment": env_info,
        "runs": results,
    }
    out_path = os.path.join(ROOT, "docs", "audit", "benchmark_rtx3060.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print("BENCHMARK COMPLETE:", json.dumps(out, indent=2))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:5173")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--duration", type=int, default=60)
    ap.add_argument("--profile", default="balanced", choices=["performance", "balanced", "cinematic"])
    args = ap.parse_args()
    run_benchmark(args.url, args.runs, args.duration, args.profile)
