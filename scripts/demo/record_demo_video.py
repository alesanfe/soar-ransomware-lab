#!/usr/bin/env python3
"""Graba un vídeo de la demo del TFM con Playwright (record_video -> .webm).

Recorre las pantallas clave del sistema en vivo siguiendo docs/demo/demo-script.md:
  1. Portada (HTML local)
  2. Grafana — dashboard KPI E2E
  3. docs-site — informe e2e_report
  4. web-management — panel de operación
  5. Alerta maliciosa en vivo -> Shuffle UI (ejecución) -> TheHive (caso)
  6. Cierre (HTML local)

Salida: reports/demo/demo_video/*.webm
Credenciales: leídas de .env.full (nunca impresas).
"""

import re
import subprocess
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
VIDEO_DIR = ROOT / "reports" / "demo" / "demo_video"
VIDEO_DIR.mkdir(parents=True, exist_ok=True)

ENV_FILE = ROOT / ".env.full"


def env(key, default=""):
    for line in ENV_FILE.read_text(encoding="utf-8", errors="ignore").splitlines():
        m = re.match(rf"^{re.escape(key)}=(.*)$", line.strip())
        if m:
            return m.group(1).strip().strip('"').strip("'")
    return default


GRAFANA_USER = env("GRAFANA_ADMIN_USER", "admin")
GRAFANA_PASS = env("GRAFANA_ADMIN_PASSWORD")
TH_USER = env("THEHIVE_ADMIN_USER", "admin@thehive.local")
TH_PASS = env("THEHIVE_ADMIN_PASSWORD")
WM_USER = env("WEB_UI_USER", "admin")
WM_PASS = env("WEB_UI_PASSWORD")
SH_USER = env("SHUFFLE_DEFAULT_USERNAME")
SH_PASS = env("SHUFFLE_DEFAULT_PASSWORD")

GRAFANA = "https://localhost:18084"
DOCS = "http://localhost:18086/soar-ransomware-lab/docs/reports/e2e/e2e_report/"
WEBMGMT = "http://localhost:8069/"
SHUFFLE = "http://localhost:8079/"
THEHIVE = "https://localhost:18100/"

INTRO_HTML = """<!doctype html><html><body style="margin:0;height:100vh;display:flex;flex-direction:column;
background:#1B2A4A;color:#fff;font-family:Calibri,Arial;align-items:center;justify-content:center">
<h1 style="font-size:64px;margin:0 0 20px">SOAR Ransomware Lab</h1>
<h2 style="font-size:30px;font-weight:normal;color:#14B8A6;margin:0 0 40px">
Trabajo Fin de Máster — defensa</h2>
<p style="font-size:22px;color:#BF D4 F0">Pipeline SOAR: detección → decisión → contención → métricas</p>
<p style="font-size:18px;color:#9FB6D4;margin-top:60px">campaña e2e-20261201 · 48/48 TCs · 440/440 tests</p>
</body></html>"""

OUTRO_HTML = INTRO_HTML.replace(
    "Trabajo Fin de Máster — defensa",
    "Conclusiones — preguntas",
).replace(
    "Pipeline SOAR: detección → decisión → contención → métricas",
    "MTTR −99.2 % vs baseline manual · evidencia reproducible y trazable",
)


def scroll_smooth(page, px=600, steps=20, delay=0.05):
    for _ in range(steps):
        page.mouse.wheel(0, px / steps)
        page.wait_for_timeout(int(delay * 1000))


def shot(page, name, full=False):
    p = VIDEO_DIR / f"{name}.png"
    page.screenshot(path=str(p), full_page=full)
    print(f"  [shot] {p.name}")


def main():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        ctx = browser.new_context(
            viewport={"width": 1600, "height": 900},
            record_video_dir=str(VIDEO_DIR),
            record_video_size={"width": 1600, "height": 900},
            ignore_https_errors=True,
        )
        page = ctx.new_page()

        # ── 1. Portada ────────────────────────────────────────────────
        print("== 1/7 Portada")
        page.goto("data:text/html," + INTRO_HTML.replace("\n", "%0A"))
        page.wait_for_timeout(6000)
        shot(page, "01_intro")

        # ── 2. Grafana KPI dashboard ──────────────────────────────────
        print("== 2/7 Grafana")
        page.goto(GRAFANA + "/login")
        page.wait_for_timeout(2500)
        try:
            page.fill('input[name="user"]', GRAFANA_USER)
            page.fill('input[name="password"]', GRAFANA_PASS)
            page.click('button[type="submit"]')
            page.wait_for_timeout(4000)
        except Exception as e:
            print("  grafana login falló:", e)
        # Buscar el dashboard E2E-Quality / KPI
        page.goto(GRAFANA + "/dashboards")
        page.wait_for_timeout(3000)
        shot(page, "02_grafana_dashboards")
        # Abrir el dashboard E2E si existe
        try:
            page.goto(GRAFANA + "/d/soar-e2e-quality/soar-e2e-quality")
            page.wait_for_timeout(5000)
        except Exception:
            pass
        shot(page, "03_grafana_e2e")
        scroll_smooth(page, 500, 15)
        page.wait_for_timeout(2000)
        shot(page, "04_grafana_scrolled")

        # ── 3. docs-site: informe E2E ─────────────────────────────────
        print("== 3/7 Informe E2E (docs-site)")
        page.goto(DOCS)
        page.wait_for_timeout(5000)
        shot(page, "05_e2e_report_top", full=True)
        scroll_smooth(page, 900, 25, 0.04)
        page.wait_for_timeout(1500)
        shot(page, "06_e2e_report_mid", full=True)
        scroll_smooth(page, 900, 25, 0.04)
        page.wait_for_timeout(1500)
        shot(page, "07_e2e_report_lower", full=True)

        # ── 4. web-management ─────────────────────────────────────────
        print("== 4/7 web-management")
        page.goto(WEBMGMT)
        page.wait_for_timeout(4000)
        try:
            page.fill('#username', WM_USER)
            page.fill('#password', WM_PASS)
            page.click('#loginBtn')
            page.wait_for_timeout(6000)
        except Exception as e:
            print("  webmgmt login falló:", e)
        shot(page, "08_webmgmt")
        scroll_smooth(page, 500, 12)
        page.wait_for_timeout(1500)
        shot(page, "09_webmgmt_scrolled")

        # ── 5. Alerta en vivo + Shuffle + TheHive ─────────────────────
        print("== 5/7 Alerta maliciosa en vivo")
        # Disparar la alerta mientras el vídeo muestra las dashboards
        subprocess.Popen(
            ["docker", "exec", "soar_api", "python3", "-m",
             "soar_lab.infrastructure.messaging.send_alert",
             "--type", "malicious", "--single"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        page.goto(SHUFFLE)
        page.wait_for_timeout(5000)
        try:
            page.fill('#emailfield', SH_USER)
            page.fill('#outlined-password-input', SH_PASS)
            page.keyboard.press("Enter")
            page.wait_for_timeout(8000)
        except Exception as e:
            print("  shuffle login falló:", e)
        shot(page, "10_shuffle")
        scroll_smooth(page, 400, 10)
        page.wait_for_timeout(10000)  # dar tiempo al workflow
        shot(page, "11_shuffle_after_alert")

        print("== 6/7 TheHive")
        page.goto(THEHIVE)
        page.wait_for_timeout(4000)
        try:
            page.fill('#loginForm_login', TH_USER)
            page.fill('#loginForm_password', TH_PASS)
            page.click('button:has-text("Let me in")')
            page.wait_for_timeout(6000)
        except Exception as e:
            print("  thehive login falló:", e)
        shot(page, "12_thehive")
        try:
            page.goto(THEHIVE + "cases")
            page.wait_for_timeout(4000)
        except Exception:
            pass
        shot(page, "13_thehive_cases")

        # ── 6. Cierre ─────────────────────────────────────────────────
        print("== 7/7 Cierre")
        page.goto("data:text/html," + OUTRO_HTML.replace("\n", "%0A"))
        page.wait_for_timeout(6000)
        shot(page, "14_outro")

        ctx.close()
        browser.close()

    vids = sorted(VIDEO_DIR.glob("*.webm"))
    print(f"\nVídeos generados: {len(vids)}")
    for v in vids:
        print(" ", v, f"({v.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    sys.exit(main())
