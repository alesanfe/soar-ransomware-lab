#!/usr/bin/env python3
"""Genera las diapositivas de defensa del TFM (SOAR Ransomware Lab).

Salida: docs/demo/slides/TFM_defensa_slides.pptx  (16:9)

Datos: campaña e2e-20261201-151942-dde3f3d2 + reports/experiments/kpi-analysis.md.
Las figuras se toman de docs/thesis/figures/ (fuente de verdad de la tesis).
"""

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt, Emu

ROOT = Path(__file__).resolve().parents[2]
FIG = ROOT / "docs" / "thesis" / "figures"
OUT = ROOT / "docs" / "demo" / "slides" / "TFM_defensa_slides.pptx"

# Paleta
NAVY = RGBColor(0x1B, 0x2A, 0x4A)
BLUE = RGBColor(0x2E, 0x86, 0xAB)
TEAL = RGBColor(0x14, 0x8F, 0x8F)
AMBER = RGBColor(0xE8, 0xA3, 0x3D)
RED = RGBColor(0xC0, 0x39, 0x2B)
GREEN = RGBColor(0x3E, 0x8E, 0x5A)
GREY = RGBColor(0x55, 0x5F, 0x6E)
LIGHT = RGBColor(0xF2, 0xF5, 0xF9)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
DARK = RGBColor(0x22, 0x22, 0x22)

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]


def slide():
    return prs.slides.add_slide(BLANK)


def box(s, x, y, w, h):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    return tf


def para(tf, text, size=18, bold=False, color=DARK, align=PP_ALIGN.LEFT,
         space_after=6, first=False, italic=False):
    p = tf.paragraphs[0] if first and not tf.paragraphs[0].runs else tf.add_paragraph()
    p.alignment = align
    p.space_after = Pt(space_after)
    r = p.add_run()
    r.text = text
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.italic = italic
    r.font.color.rgb = color
    r.font.name = "Calibri"
    return p


def title_bar(s, text, subtitle=None):
    bar = s.shapes.add_shape(1, Inches(0), Inches(0), prs.slide_width, Inches(0.9))
    bar.fill.solid()
    bar.fill.fore_color.rgb = NAVY
    bar.line.fill.background()
    tf = bar.text_frame
    tf.margin_left = Inches(0.5)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    para(tf, text, size=28, bold=True, color=WHITE, first=True)
    if subtitle:
        para(tf, subtitle, size=14, color=RGBColor(0xBF, 0xD4, 0xF0), space_after=0)
    # acento inferior
    acc = s.shapes.add_shape(1, Inches(0), Inches(0.9), prs.slide_width, Inches(0.06))
    acc.fill.solid()
    acc.fill.fore_color.rgb = TEAL
    acc.line.fill.background()


def bullets(s, items, x=0.7, y=1.25, w=12.0, h=5.8, size=17):
    tf = box(s, x, y, w, h)
    for i, (txt, lvl, col, b) in enumerate(items):
        para(tf, txt, size=size - lvl * 2, bold=b, color=col or DARK,
             space_after=8, first=(i == 0))


def pic(s, name, x, y, w=None, h=None):
    p = FIG / name
    if not p.exists():
        return None
    kw = {}
    if w: kw["width"] = Inches(w)
    if h: kw["height"] = Inches(h)
    return s.shapes.add_picture(str(p), Inches(x), Inches(y), **kw)


def table(s, data, x, y, w, h, col_w=None, hdr_color=NAVY, size=13):
    rows, cols = len(data), len(data[0])
    gf = s.shapes.add_table(rows, cols, Inches(x), Inches(y), Inches(w), Inches(h))
    t = gf.table
    if col_w:
        for i, cw in enumerate(col_w):
            t.columns[i].width = Inches(cw)
    for ri, row in enumerate(data):
        for ci, val in enumerate(row):
            cell = t.cell(ri, ci)
            cell.text = str(val)
            for p in cell.text_frame.paragraphs:
                for r in p.runs:
                    r.font.size = Pt(size)
                    r.font.name = "Calibri"
                    if ri == 0:
                        r.font.bold = True
                        r.font.color.rgb = WHITE
                    else:
                        r.font.color.rgb = DARK
            cell.fill.solid()
            cell.fill.fore_color.rgb = hdr_color if ri == 0 else (LIGHT if ri % 2 else WHITE)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    return t


def footer(s, n):
    tf = box(s, 11.6, 7.05, 1.6, 0.4)
    para(tf, str(n), size=11, color=GREY, align=PP_ALIGN.RIGHT, first=True)


def kpi_card(s, x, y, w, h, value, label, color=BLUE):
    card = s.shapes.add_shape(1, Inches(x), Inches(y), Inches(w), Inches(h))
    card.fill.solid()
    card.fill.fore_color.rgb = LIGHT
    card.line.color.rgb = RGBColor(0xD5, 0xDE, 0xEA)
    tf = card.text_frame
    tf.word_wrap = True
    tf.margin_top = Inches(0.12)
    para(tf, value, size=30, bold=True, color=color, align=PP_ALIGN.CENTER,
         space_after=2, first=True)
    para(tf, label, size=13, color=GREY, align=PP_ALIGN.CENTER, space_after=0)


# ── 1. Portada ──────────────────────────────────────────────────────────────
s = slide()
bg = s.shapes.add_shape(1, 0, 0, prs.slide_width, prs.slide_height)
bg.fill.solid(); bg.fill.fore_color.rgb = NAVY; bg.line.fill.background()
bar = s.shapes.add_shape(1, Inches(0), Inches(5.6), prs.slide_width, Inches(0.06))
bar.fill.solid(); bar.fill.fore_color.rgb = TEAL; bar.line.fill.background()
tf = box(s, 1.0, 1.7, 11.3, 3.4)
para(tf, "Laboratorio SOAR para respuesta ante ransomware", size=40, bold=True,
     color=WHITE, first=True, space_after=14)
para(tf, "Orquestación, automatización y respuesta con Shuffle, Cortex, TheHive y MISP",
     size=20, color=RGBColor(0xBF, 0xD4, 0xF0), space_after=26)
para(tf, "Trabajo Fin de Máster — defensa", size=18, color=TEAL, space_after=4)
para(tf, "Autor · Programa · Tutor · Fecha", size=15, color=RGBColor(0x9F, 0xB6, 0xD4),
     space_after=0)

# ── 2. Índice ───────────────────────────────────────────────────────────────
s = slide(); title_bar(s, "Índice")
items = [
    "1. Problema y motivación", "2. Arquitectura del sistema",
    "3. Pipeline de respuesta", "4. Metodología experimental",
    "5. Resultados — efectividad", "6. Resultados — análisis estadístico",
    "7. Resultados — robustez y calidad", "8. Reproducibilidad",
    "9. Limitaciones", "10. Conclusiones y trabajo futuro",
]
cols = [items[:5], items[5:]]
for ci, col_items in enumerate(cols):
    tf = box(s, 1.0 + ci * 6.0, 1.5, 5.6, 5.4)
    for i, t in enumerate(col_items):
        para(tf, t, size=20, bold=True, color=NAVY, space_after=16,
             first=(i == 0))
footer(s, 2)

# ── 3. Problema y motivación ────────────────────────────────────────────────
s = slide(); title_bar(s, "Problema y motivación")
bullets(s, [
    ("El ransomware cifra datos y exige rescate: cada minuto de MTTR cuesta dinero y exposición.", 0, None, True),
    ("La respuesta manual típica se mide en horas; la contención depende de la disponibilidad y velocidad del analista.", 0, None, False),
    ("Pregunta de investigación: ¿cuánto puede reducir el MTTR un pipeline SOAR orquestado con Shuffle + Cortex + TheHive + MISP?", 0, BLUE, True),
    ("Contribución: laboratorio reproducible + evidencia experimental cuantificada — no solo funcional.", 0, TEAL, True),
    ("Baseline de referencia: MTTR manual = 3600 s (convención documentada; sensibilidad analizada 900–7200 s).", 1, GREY, False),
])
footer(s, 3)

# ── 4. Arquitectura ─────────────────────────────────────────────────────────
s = slide(); title_bar(s, "Arquitectura del sistema", "Hexagonal + stack Docker Compose aislado")
bullets(s, [
    ("Dominio puro sin dependencias de infraestructura; adaptadores conectados en composition.py", 0, NAVY, True),
    ("Capas: domain → application → infrastructure → interfaces (API FastAPI)", 0, None, False),
    ("Stack: TheHive 5 · Cortex · Shuffle (+Orborus) · MISP · OpenSearch/Elasticsearch", 0, None, False),
    ("Observabilidad: Grafana · Loki · Promtail · Tempo · Prometheus", 0, None, False),
    ("Estado: Redis · 45 contenedores healthy en 3 redes aisladas", 0, None, False),
    ("Seguridad: secretos por env/archivos, JWT, RBAC 4 roles, TLS interno, supply-chain (SBOM, Trivy, pins @sha256)", 0, None, False),
], x=0.7, y=1.25, w=6.3, h=5.8, size=16)
kpi_card(s, 7.4, 1.6, 2.6, 1.5, "45", "contenedores", TEAL)
kpi_card(s, 10.2, 1.6, 2.6, 1.5, "3", "redes aisladas", BLUE)
kpi_card(s, 7.4, 3.4, 2.6, 1.5, "100%", "workflows FINISHED", GREEN)
kpi_card(s, 10.2, 3.4, 2.6, 1.5, "19", "técnicas MITRE", AMBER)
footer(s, 4)

# ── 5. Pipeline ─────────────────────────────────────────────────────────────
s = slide(); title_bar(s, "Pipeline de respuesta", "Flujo de una alerta, de extremo a extremo")
steps = [
    ("Alerta SIEM", "simulador / ingest"),
    ("Validación", "schema + sanitización + idempotencia"),
    ("Decisión", "IoCs MISP + Tenzir + red + logs"),
    ("Caso TheHive", "gestión del incidente"),
    ("Cortex", "analyzers de IoC"),
    ("Contención", "acciones orquestadas"),
    ("Métricas", "soar-metrics → Grafana"),
]
x = 0.55
for i, (t, d) in enumerate(steps):
    card = s.shapes.add_shape(1, Inches(x), Inches(1.9), Inches(1.68), Inches(1.5))
    card.fill.solid(); card.fill.fore_color.rgb = NAVY if i % 2 == 0 else BLUE
    card.line.fill.background()
    ctf = card.text_frame; ctf.word_wrap = True
    para(ctf, t, size=14, bold=True, color=WHITE, align=PP_ALIGN.CENTER,
         first=True, space_after=3)
    para(ctf, d, size=10, color=RGBColor(0xC9, 0xD8, 0xEC), align=PP_ALIGN.CENTER, space_after=0)
    if i < len(steps) - 1:
        atf = box(s, x + 1.62, 2.5, 0.5, 0.4)
        para(atf, "→", size=22, bold=True, color=TEAL,
             align=PP_ALIGN.CENTER, first=True)
bullets(s, [
    ("Cada etapa deja evidencia: execution_id correlaciona trazas OTel, logs Loki y métricas.", 0, None, False),
    ("D2 gate: alertas rechazadas no contaminan las métricas del pipeline.", 0, None, False),
    ("Decisiones explicables: GET /soar/shuffle/decisions expone score, veredicto y factores.", 0, None, False),
], y=4.1, size=16)
footer(s, 5)

# ── 6. Metodología ──────────────────────────────────────────────────────────
s = slide(); title_bar(s, "Metodología experimental")
bullets(s, [
    ("Suite E2E: 48 casos funcionales (TC-00..TC-42) + 6 KPI + resiliencia + UI/accesibilidad.", 0, None, True),
    ("Campaña limpia: e2e-20261201-151942-dde3f3d2 — 440 tests, artefactos JSON + junit por test.", 0, None, False),
    ("Taxonomía de evidencia: test_status / evidence_status / overall_status por perfil de test.", 0, None, False),
    ("Trazabilidad: campaign_manifest.json con inventario sha256 de todos los artefactos.", 0, None, False),
    ("Aleatoriedad controlada: pytest-randomly con semilla registrada en environment.json.", 0, None, False),
    ("Análisis estadístico: bootstrap percentil B=10000, α=0.05, semilla fija — IC95% reproducibles.", 0, None, False),
    ("Validación cruzada: junit vs artefactos JSON (latest-wins por nodeid).", 0, None, False),
], size=16)
footer(s, 6)

# ── 7. Resultados efectividad ───────────────────────────────────────────────
s = slide(); title_bar(s, "Resultados — efectividad", "Campaña E2E 2026-12-01")
kpi_card(s, 0.6, 1.3, 2.9, 1.4, "48/48", "TCs PASSED", GREEN)
kpi_card(s, 3.8, 1.3, 2.9, 1.4, "440/440", "tests PASSED", GREEN)
kpi_card(s, 7.0, 1.3, 2.9, 1.4, "368", "alertas procesadas", BLUE)
kpi_card(s, 10.2, 1.3, 2.6, 1.4, "432", "workflows FINISHED", TEAL)
table(s, [
    ["Métrica MTTR", "Manual (baseline)", "SOAR medido", "Reducción"],
    ["Promedio", "3600 s", "29.71 s", "99.2 %"],
    ["Mediana (P50)", "3600 s", "14.21 s", "99.6 %"],
    ["P90", "3600 s", "72.57 s", "98.0 %"],
    ["P95", "3600 s", "134.57 s", "96.3 %"],
], 0.7, 3.0, 7.4, 2.6, col_w=[2.0, 1.7, 1.7, 1.6], size=14)
bullets(s, [
    ("Objetivos TFM: 7/7 cumplidos (umbral P50 ≤ 120 s → medido 14.21 s).", 0, GREEN, True),
    ("Contención: 84.7 % · Automatización: 100 % · MTTD mediana: 7.0 s", 0, None, False),
    ("Casos TheHive: 376 (InProgress 313 · FalsePositive 57 · New 5 · TP 1)", 0, None, False),
], x=8.5, y=3.0, w=4.3, h=3.4, size=15)
pic(s, "Fig1_3_mttr_comparison.png", 0.7, 5.9, w=5.6)
footer(s, 7)

# ── 8. Análisis estadístico ─────────────────────────────────────────────────
s = slide(); title_bar(s, "Resultados — análisis estadístico", "n = 728 MTTR computables (soar-metrics)")
table(s, [
    ["Estimador", "Valor", "IC95% bootstrap"],
    ["Media", "65.51 s", "[57.85, 73.46] s"],
    ["Mediana (P50)", "24.28 s", "—"],
    ["P90", "169.90 s", "—"],
    ["P95", "279.78 s", "—"],
    ["Mejora vs 3600 s", "98.2 %", "[98.0 %, 98.4 %]"],
], 0.7, 1.4, 6.2, 3.0, col_w=[2.4, 1.8, 2.4], size=15)
bullets(s, [
    ("Speedup ≈ 55× sobre baseline manual de 3600 s.", 0, GREEN, True),
    ("Análisis de sensibilidad del baseline: {900, 1800, 3600, 5400, 7200} s → mejora 92.7 %–99.1 %.", 0, None, False),
    ("Distribución completa publicada: media, σ, cuantiles, cercos de Tukey, histograma — la cola larga se documenta honestamente.", 0, None, False),
    ("Bootstrap percentil B=10000, semilla=20261201 — resultados reproducibles.", 0, None, False),
], x=7.4, y=1.5, w=5.4, h=4.5, size=15)
pic(s, "GE2_percentiles.png", 0.7, 4.8, w=5.8)
footer(s, 8)

# ── 9. Robustez y calidad ───────────────────────────────────────────────────
s = slide(); title_bar(s, "Resultados — robustez y calidad")
bullets(s, [
    ("Resiliencia E2E: TC-18 (reciclaje de JVMs TheHive/Cortex), TC-36 (outages ES/Loki/Tempo), TC-42 — fallos acotados + recuperación.", 0, None, True),
    ("Mutation testing: 6518 mutantes — score detected 100 %, killed-only 72.2 % (timeouts = detección; muestreo de equivalentes documentado).", 0, None, False),
    ("Seguridad: 0 incidentes — scan-secrets limpio, 120 tests security, Trivy/SBOM/pip-audit en CI (0 vulns en 218 deps).", 0, None, False),
    ("Contrato API: OpenAPI↔rutas diff = 0; fuzz schemathesis encontró y se corrigieron 5 bugs reales de contrato.", 0, None, False),
    ("Performance: admission path ~20–35 POST/s, P95 < 100 ms; soak 4 req/s × 120 s → 481 req, P95 23 ms.", 0, None, False),
    ("Batería completa: 5225+ tests no-E2E verdes; suite total 6481 coleccionados.", 0, None, False),
], size=16)
pic(s, "threshold_compliance.png", 7.6, 1.6, w=5.2)
footer(s, 9)

# ── 10. Reproducibilidad ────────────────────────────────────────────────────
s = slide(); title_bar(s, "Reproducibilidad", "Toda la evidencia se regenera desde el repo")
bullets(s, [
    ("make reproduce-thesis: cadena completa prereqs → tests → informes → paquete.", 0, NAVY, True),
    ("Paquete autónomo: reports/repro/soar-tfm-repro-<fecha>/ — REPRODUCE.md, results/, pins/, SHA256SUMS.", 0, None, False),
    ("Locks pineados: requirements-*.lock, imágenes Docker @sha256.", 0, None, False),
    ("Dataset anonimizado: datasets/soar-ransomware-alerts-v1.jsonl — 100 alertas deterministas (seed publicada).", 0, None, False),
    ("Manifiesto de campaña verificable: campaign-manifest --verify → PASSED.", 0, None, False),
    ("Docs-site estático con toda la evidencia publicada (Docusaurus → nginx).", 0, None, False),
], size=17)
footer(s, 10)

# ── 11. Limitaciones ────────────────────────────────────────────────────────
s = slide(); title_bar(s, "Limitaciones", "Sección honesta — clave para la defensa")
bullets(s, [
    ("Laboratorio simulado: datos sintéticos, no un incidente real de producción.", 0, AMBER, True),
    ("Baseline manual asumido (3600 s), no medido en una organización real — sensibilidad {900..7200 s} reportada.", 0, None, False),
    ("Mutation testing: timeout-rate 27.9 % depende de la carga de la máquina.", 0, None, False),
    ("Single-node OpenSearch/Elasticsearch: estado yellow esperado (sin réplicas).", 0, None, False),
    ("El tiempo de respuesta incluye solo el pipeline orquestado — no el juicio del analista humano.", 0, None, False),
    ("Escala limitada a un único tenant y un workflow ransomware + uno observe-only.", 0, None, False),
], size=17)
footer(s, 11)

# ── 12. Conclusiones ────────────────────────────────────────────────────────
s = slide(); title_bar(s, "Conclusiones y trabajo futuro")
bullets(s, [
    ("Conclusión: el pipeline SOAR reduce el MTTR ~98–99 % vs baseline manual en el laboratorio,", 0, GREEN, True),
    ("con evidencia reproducible, auditada y estadísticamente caracterizada (IC95% bootstrap).", 0, GREEN, True),
    ("La trazabilidad completa (manifest sha256 + artefactos por test) hace la evidencia verificable por terceros.", 0, None, False),
    ("Trabajo futuro: validación con datos reales anonimizados de un SOC;", 0, BLUE, False),
    ("comparación contra SOAR comerciales; chaos engineering continuo; multi-tenant;", 0, BLUE, False),
    ("integración de LLMs para análisis de alertas y playbooks generativos.", 0, BLUE, False),
], y=1.5, size=18)
footer(s, 12)

# ── 13. Cierre ──────────────────────────────────────────────────────────────
s = slide()
bg = s.shapes.add_shape(1, 0, 0, prs.slide_width, prs.slide_height)
bg.fill.solid(); bg.fill.fore_color.rgb = NAVY; bg.line.fill.background()
tf = box(s, 1.0, 2.6, 11.3, 2.4)
para(tf, "Resumen", size=20, color=TEAL, bold=True, first=True, space_after=10)
para(tf, "Laboratorio SOAR reproducible que demuestra una reducción del ~99 % del MTTR",
     size=26, bold=True, color=WHITE, space_after=6)
para(tf, "frente a la respuesta manual, con evidencia cuantificada y trazable.",
     size=26, bold=True, color=WHITE, space_after=22)
para(tf, "Gracias — preguntas", size=22, color=RGBColor(0xBF, 0xD4, 0xF0), space_after=0)

OUT.parent.mkdir(parents=True, exist_ok=True)
prs.save(str(OUT))
print(f"OK: {OUT} ({len(prs.slides.__iter__.__self__._sldIdLst)} slides)")
