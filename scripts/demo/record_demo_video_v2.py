#!/usr/bin/env python3
"""Demo narrada del TFM — v2 profesional.

Fases:
  1. Genera narración TTS por escena (edge-tts, es-ES-ElviraNeural).
  2. Graba cada escena con Playwright en su propio contexto -> scenes/NN.webm
     (cada escena espera lo suficiente para cubrir su audio + margen).
  3. Ensambla: concat de vídeos + audio WAV padding -> TFM_demo_narrado.mp4
     + subtítulos .srt.

Salida: reports/demo/demo_video_v2/
"""

import asyncio
import json
import re
import subprocess
import sys
import time
from pathlib import Path

import edge_tts
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports" / "demo" / "demo_video_v2"
SCENES_DIR = OUT / "scenes"
AUDIO_DIR = OUT / "audio"
SCENES_DIR.mkdir(parents=True, exist_ok=True)
AUDIO_DIR.mkdir(parents=True, exist_ok=True)

FFMPEG = "C:/Users/alex0/AppData/Local/Programs/Python/Python313/Lib/site-packages/imageio_ffmpeg/binaries/ffmpeg-win-x86_64-v9.0.2.exe"
VOICE = "es-ES-ElviraNeural"

ENV_FILE = ROOT / ".env.full"


def env(key, default=""):
    for line in ENV_FILE.read_text(encoding="utf-8", errors="ignore").splitlines():
        m = re.match(rf"^{re.escape(key)}=(.*)$", line.strip())
        if m:
            return m.group(1).strip().strip('"').strip("'")
    return default


GRAFANA = "https://localhost:18084"
DOCS = "http://localhost:18086/soar-ransomware-lab/docs/reports/e2e/e2e_report/"
DOCS_INDEX = "http://localhost:18086/soar-ransomware-lab/"
WEBMGMT = "http://localhost:8069/"
SHUFFLE = "http://localhost:8079/"
THEHIVE = "https://localhost:18100/"
WF_URL = SHUFFLE + "/workflows/0a93d271-989e-42a5-a24d-14ed87ca2f96"

# ── Guion: (id, narración, tarjeta título, subtítulo) ────────────────────────
SCRIPT = [
    ("01_intro",
     "Laboratorio SOAR para respuesta ante ransomware. Este vídeo muestra el "
     "sistema en funcionamiento real: un pipeline que detecta, decide y "
     "contiene amenazas de forma automática.",
     "Laboratorio SOAR para respuesta ante ransomware",
     "Trabajo Fin de Máster — defensa · pipeline detecta → decide → contiene"),
    ("02_grafana",
     "Todo el stack es observable. Grafana centraliza las métricas del pipeline: "
     "MTTR, percentiles, tasas de éxito y los objetivos de nivel de servicio de cada componente.",
     "Observabilidad",
     "Grafana: métricas del pipeline, SLOs y dashboards en vivo"),
    ("03_report",
     "La evidencia experimental es completa y reproducible. Este informe recoge la "
     "campaña end-to-end: cuarenta y ocho casos funcionales y cuatrocientos cuarenta "
     "tests en verde, con trazabilidad completa por artefactos.",
     "Evidencia experimental",
     "Informe E2E: 48/48 TCs · 440/440 tests · manifiesto sha256"),
    ("04_webmgmt",
     "La consola de operación muestra el estado del pipeline en tiempo real: "
     "ejecuciones, decisiones y salud de cada servicio.",
     "Consola de operación",
     "web-management: pipeline, servicios, tests y operaciones"),
    ("05_alerta",
     "Vamos a disparar una alerta maliciosa real contra el sistema en vivo y "
     "seguir su recorrido por el pipeline.",
     "Alerta en vivo",
     "Se envía una alerta maliciosa real al webhook del workflow"),
    ("06_shuffle",
     "Shuffle orquesta el workflow de respuesta. Cada nodo ejecuta una fase: "
     "validación, decisión con indicadores de compromiso, creación del caso, "
     "contención y métricas.",
     "Orquestación Shuffle",
     "Workflow SOAR-Ransomware-Response: DAG de orquestación"),
    ("07_thehive",
     "TheHive convierte la alerta en un caso de incidente gestionable, con "
     "tareas y observables para el analista.",
     "Gestión del incidente",
     "TheHive: la alerta se convierte en caso con tareas y observables"),
    ("08_resultados",
     "Los resultados son cuantitativos: el tiempo medio de respuesta es de "
     "veintinueve segundos, un noventa y nueve por ciento menos que la "
     "respuesta manual, con intervalos de confianza bootstrap.",
     "Resultados",
     "MTTR 29.71 s vs 3600 s manual (−99.2 %) · IC95% bootstrap"),
    ("09_repro",
     "Toda la evidencia es reproducible: manifiestos con hashes, datasets "
     "anonimizados y documentación generada automáticamente desde el repositorio.",
     "Reproducibilidad",
     "make reproduce-thesis · dataset anonimizado · SHA256SUMS"),
    ("10_outro",
     "En conclusión: un laboratorio SOAR reproducible que reduce el tiempo de "
     "respuesta más de un noventa y nueve por ciento. Gracias. Pasamos a preguntas.",
     "Conclusiones",
     "Laboratorio SOAR reproducible · MTTR −99 % · evidencia trazable"),
]

CARD_HTML = """<!doctype html><html><body style="margin:0;height:100vh;display:flex;flex-direction:column;
background:#1B2A4A;color:#fff;font-family:Calibri,Arial;align-items:center;justify-content:center">
<h1 style="font-size:52px;margin:0 0 18px;text-align:center;max-width:1100px">{title}</h1>
<h2 style="font-size:24px;font-weight:normal;color:#14B8A6;margin:0 0 60px">{sub}</h2>
<div style="width:120px;height:4px;background:#14B8A6;border-radius:2px"></div>
</body></html>"""


# ── Fase 1: TTS ─────────────────────────────────────────────────────────────
async def gen_audio():
    durs = {}
    for sid, text, _, _ in SCRIPT:
        mp3 = AUDIO_DIR / f"{sid}.mp3"
        wav = AUDIO_DIR / f"{sid}.wav"
        if not mp3.exists():
            comm = edge_tts.Communicate(text, VOICE)
            await comm.save(str(mp3))
        subprocess.run([FFMPEG, "-y", "-i", str(mp3), "-ar", "24000",
                        "-ac", "1", str(wav)], capture_output=True)
        # duración del wav
        r = subprocess.run([FFMPEG, "-i", str(wav)], capture_output=True, text=True)
        m = re.search(r"Duration: (\d+):(\d+):(\d+\.\d+)", r.stderr)
        durs[sid] = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
        print(f"  audio {sid}: {durs[sid]:.1f}s")
    return durs


def data_url(html):
    return "data:text/html," + html.replace("\n", "%0A")


# ── Helpers de escena ───────────────────────────────────────────────────────
def new_ctx(pw, sid):
    """Contexto con vídeo propio en scenes/<sid>/ (nombre auto page@hash.webm)."""
    vdir = SCENES_DIR / sid
    vdir.mkdir(parents=True, exist_ok=True)
    browser = pw.chromium.launch(headless=True)
    ctx = browser.new_context(
        viewport={"width": 1600, "height": 900},
        record_video_dir=str(vdir),
        record_video_size={"width": 1600, "height": 900},
        ignore_https_errors=True,
    )
    return browser, ctx


def close_ctx(browser, ctx, sid):
    ctx.close()
    browser.close()
    # renombrar el webm autogenerado a <sid>.webm
    webms = list((SCENES_DIR / sid).glob("*.webm"))
    if webms:
        webms[0].rename(SCENES_DIR / f"{sid}.webm")


def wait_pad(page, need_s, start):
    """Espera hasta que la escena dure need_s (medido desde start)."""
    elapsed = time.time() - start
    remaining = need_s - elapsed
    if remaining > 0:
        page.wait_for_timeout(int(remaining * 1000))


def shot(page, name):
    page.screenshot(path=str(OUT / f"{name}.png"))
    print(f"  [shot] {name}")


def login_grafana(page):
    page.goto(GRAFANA + "/login")
    page.wait_for_timeout(2500)
    try:
        page.fill('input[name="user"]', env("GRAFANA_ADMIN_USER", "admin"))
        page.fill('input[name="password"]', env("GRAFANA_ADMIN_PASSWORD"))
        page.click('button[type="submit"]')
        page.wait_for_timeout(4000)
    except Exception as e:
        print("  grafana login:", e)


def login_shuffle(page):
    page.goto(SHUFFLE + "/login")
    page.wait_for_timeout(2500)
    try:
        page.fill('#emailfield', env('SHUFFLE_DEFAULT_USERNAME'))
        page.fill('#outlined-password-input', env('SHUFFLE_DEFAULT_PASSWORD'))
        page.keyboard.press("Enter")
        page.wait_for_timeout(8000)
    except Exception as e:
        print("  shuffle login:", e)


def login_thehive(page):
    page.goto(THEHIVE)
    page.wait_for_timeout(4000)
    try:
        page.fill('#loginForm_login', env('THEHIVE_ADMIN_USER', 'admin@thehive.local'))
        page.fill('#loginForm_password', env('THEHIVE_ADMIN_PASSWORD'))
        page.click('button:has-text("Let me in")')
        page.wait_for_timeout(6000)
    except Exception as e:
        print("  thehive login:", e)


def login_webmgmt(page):
    page.goto(WEBMGMT)
    page.wait_for_timeout(3500)
    try:
        page.fill('#username', env('WEB_UI_USER', 'admin'))
        page.fill('#password', env('WEB_UI_PASSWORD'))
        page.click('#loginBtn')
        page.wait_for_timeout(6000)
    except Exception as e:
        print("  webmgmt login:", e)


def scroll(page, px=600, steps=18, delay=0.05):
    for _ in range(steps):
        page.mouse.wheel(0, px / steps)
        page.wait_for_timeout(int(delay * 1000))


# ── Fase 2: grabación por escenas ───────────────────────────────────────────
def record_scenes(durs):
    pad = 2.0  # margen final por escena

    def need(sid):
        return durs.get(sid, 8.0) + pad

    with sync_playwright() as pw:
        # 01 intro — tarjeta
        browser, ctx = new_ctx(pw, "01_intro"); page = ctx.new_page()
        t = time.time()
        _, _, title, sub = SCRIPT[0]
        page.goto(data_url(CARD_HTML.format(title=title, sub=sub)))
        wait_pad(page, need("01_intro"), t)
        shot(page, "s01"); close_ctx(browser, ctx, "01_intro")

        # 02 grafana
        browser, ctx = new_ctx(pw, "02_grafana"); page = ctx.new_page()
        t = time.time()
        login_grafana(page)
        page.goto(GRAFANA + "/d/soar-e2e-quality/soar-e2e-quality")
        page.wait_for_timeout(5000)
        scroll(page, 400, 10)
        wait_pad(page, need("02_grafana"), t)
        shot(page, "s02"); close_ctx(browser, ctx, "02_grafana")

        # 03 informe E2E
        browser, ctx = new_ctx(pw, "03_report"); page = ctx.new_page()
        t = time.time()
        page.goto(DOCS)
        page.wait_for_timeout(4500)
        scroll(page, 900, 22, 0.04)
        page.wait_for_timeout(1200)
        scroll(page, 900, 22, 0.04)
        wait_pad(page, need("03_report"), t)
        shot(page, "s03"); close_ctx(browser, ctx, "03_report")

        # 04 web-management (pipeline)
        browser, ctx = new_ctx(pw, "04_webmgmt"); page = ctx.new_page()
        t = time.time()
        login_webmgmt(page)
        try:
            page.click('a[data-nav="sec-pipeline"], nav a:has-text("Pipeline")')
            page.wait_for_timeout(3000)
        except Exception:
            page.goto(WEBMGMT + "#sec-pipeline")
            page.wait_for_timeout(3000)
        scroll(page, 450, 10)
        wait_pad(page, need("04_webmgmt"), t)
        shot(page, "s04"); close_ctx(browser, ctx, "04_webmgmt")

        # 05 alerta en vivo — tarjeta + envío real
        browser, ctx = new_ctx(pw, "05_alerta"); page = ctx.new_page()
        t = time.time()
        _, _, title, sub = SCRIPT[4]
        page.goto(data_url(CARD_HTML.format(title=title, sub=sub)))
        page.wait_for_timeout(1500)
        subprocess.Popen(
            ["docker", "exec", "soar_api", "python3", "-m",
             "soar_lab.infrastructure.messaging.send_alert",
             "--type", "malicious", "--single"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        page.wait_for_timeout(4000)
        # mostrar webmgmt recibiendo la ejecución
        try:
            login_webmgmt(page)
        except Exception:
            pass
        wait_pad(page, need("05_alerta"), t)
        shot(page, "s05"); close_ctx(browser, ctx, "05_alerta")

        # 06 shuffle workflow canvas
        browser, ctx = new_ctx(pw, "06_shuffle"); page = ctx.new_page()
        t = time.time()
        login_shuffle(page)
        page.goto(WF_URL, wait_until="domcontentloaded", timeout=45000)
        page.wait_for_timeout(15000)  # canvas grande
        scroll(page, 300, 8)
        wait_pad(page, need("06_shuffle"), t)
        shot(page, "s06"); close_ctx(browser, ctx, "06_shuffle")

        # 07 thehive casos -> caso reciente
        browser, ctx = new_ctx(pw, "07_thehive"); page = ctx.new_page()
        t = time.time()
        login_thehive(page)
        try:
            page.goto(THEHIVE + "cases", wait_until="domcontentloaded", timeout=30000)
            page.wait_for_timeout(6000)
            # abrir el primer caso de la tabla
            page.click("table tbody tr:first-child, .case-list a:first-child, a[href*='case']")
            page.wait_for_timeout(6000)
        except Exception as e:
            print("  thehive case open:", e)
        wait_pad(page, need("07_thehive"), t)
        shot(page, "s07"); close_ctx(browser, ctx, "07_thehive")

        # 08 resultados — volver al informe (sección MTTR)
        browser, ctx = new_ctx(pw, "08_resultados"); page = ctx.new_page()
        t = time.time()
        page.goto(DOCS)
        page.wait_for_timeout(4500)
        # bajar a la sección de MTRT/percentiles
        for _ in range(14):
            page.mouse.wheel(0, 800)
            page.wait_for_timeout(120)
        page.wait_for_timeout(2000)
        wait_pad(page, need("08_resultados"), t)
        shot(page, "s08"); close_ctx(browser, ctx, "08_resultados")

        # 09 reproducibilidad — docs-site índice / thesis reports
        browser, ctx = new_ctx(pw, "09_repro"); page = ctx.new_page()
        t = time.time()
        page.goto(DOCS_INDEX)
        page.wait_for_timeout(4500)
        scroll(page, 500, 12)
        wait_pad(page, need("09_repro"), t)
        shot(page, "s09"); close_ctx(browser, ctx, "09_repro")

        # 10 outro — tarjeta
        browser, ctx = new_ctx(pw, "10_outro"); page = ctx.new_page()
        t = time.time()
        _, _, title, sub = SCRIPT[9]
        page.goto(data_url(CARD_HTML.format(title=title, sub=sub)))
        wait_pad(page, need("10_outro"), t)
        shot(page, "s10"); close_ctx(browser, ctx, "10_outro")


# ── Fase 3: ensamblaje ──────────────────────────────────────────────────────
def probe_duration(path):
    r = subprocess.run([FFMPEG, "-i", str(path)], capture_output=True, text=True)
    m = re.search(r"Duration: (\d+):(\d+):(\d+\.\d+)", r.stderr)
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def assemble(durs):
    vids = []
    for sid, *_ in SCRIPT:
        webms = [SCENES_DIR / f"{sid}.webm"]
        if not webms:
            print(f"  !! sin vídeo para {sid}")
            continue
        vids.append((sid, webms[0]))

    # concat vídeo (mismo codec webm -> copy)
    lst = OUT / "videos.txt"
    lst.write_text("".join(f"file '{v.as_posix()}'\n" for _, v in vids))
    video_only = OUT / "video_only.webm"
    subprocess.run([FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-c", "copy", str(video_only)], capture_output=True)

    # audio: cada wav -> apad al tamaño del vídeo de su escena + concat
    # duración real de cada escena de vídeo:
    scene_durs = []
    for sid, v in vids:
        scene_durs.append((sid, probe_duration(v)))

    audio_parts = []
    for sid, dur in scene_durs:
        wav = AUDIO_DIR / f"{sid}.wav"
        padded = AUDIO_DIR / f"{sid}_pad.wav"
        subprocess.run([FFMPEG, "-y", "-i", str(wav), "-af",
                        f"apad=whole_dur={dur:.2f}", "-t", f"{dur:.2f}",
                        "-ar", "24000", "-ac", "1", str(padded)],
                       capture_output=True)
        audio_parts.append(padded)

    alst = OUT / "audio.txt"
    alst.write_text("".join(f"file '{p.as_posix()}'\n" for p in audio_parts))
    audio_wav = OUT / "audio_full.wav"
    subprocess.run([FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", str(alst),
                    "-c", "copy", str(audio_wav)], capture_output=True)

    # mux final mp4
    final = OUT / "TFM_demo_narrado.mp4"
    subprocess.run([FFMPEG, "-y", "-i", str(video_only), "-i", str(audio_wav),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
                    "-c:a", "aac", "-b:a", "128k", "-shortest",
                    "-movflags", "+faststart", str(final)], capture_output=True)

    # subtítulos srt con tiempos acumulados
    srt = OUT / "TFM_demo_narrado.srt"
    t = 0.0
    lines = []
    for (sid, text, _, _), (_, dur) in zip(SCRIPT, scene_durs):
        # la narración empieza ~0.5s dentro de la escena
        a = t + 0.5
        b = min(t + dur - 0.3, a + durs.get(sid, 8) + 0.5)
        h1, m1, s1 = int(a // 3600), int(a % 3600 // 60), a % 60
        h2, m2, s2 = int(b // 3600), int(b % 3600 // 60), b % 60
        lines.append(f"{len(lines)+1}\n{int(h1):02d}:{int(m1):02d}:{s1:05.2f} --> "
                     f"{int(h2):02d}:{int(m2):02d}:{s2:05.2f}\n{text}\n")
        t += dur
    srt.write_text("\n".join(lines), encoding="utf-8")

    print(f"\nFINAL: {final} ({final.stat().st_size/1e6:.1f} MB)")
    print(f"SRT:   {srt}")
    print(f"Duración total: {t:.1f}s")


def main():
    print("== Fase 1: TTS ==")
    durs = asyncio.run(gen_audio())
    (OUT / "timings.json").write_text(json.dumps(durs, indent=2))
    print("== Fase 2: grabación ==")
    record_scenes(durs)
    print("== Fase 3: ensamblaje ==")
    assemble(durs)


if __name__ == "__main__":
    sys.exit(main())
