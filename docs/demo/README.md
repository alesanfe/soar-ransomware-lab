---
id: DEMO-README
title: "Material de defensa del TFM — SOAR Ransomware Lab"
description: "`record_demo_video_v2.py` genera la narración TTS por escena"
type: reference
subtype: index
audience: [maintainer, reviewer]
owner: soar-team
status: active
criticality: medium
language: es
created: 2026-08-25
last_reviewed: 2026-12-02
next_review: 2027-12-02
review_cycle_days: 365
related: [DEMO-PRESENTATION-OUTLINE, DEMO-DEMO-SCRIPT, DEMO-OFFLINE-DEMO, DEMO-REHEARSAL-CHECKLIST, DOC-README, DOC-C-README, CTL-README, EVD-README]
tags: [tutorial, demo, reference, index]
---

# Material de defensa del TFM — SOAR Ransomware Lab

## Índice

- [Contenido](#contenido)
- [Generar / regenerar](#generar--regenerar)
- [Vídeo de la demo (narrado)](#vídeo-de-la-demo-narrado)
- [Estado de preparación](#estado-de-preparación)
- [Números canónicos para citar (campaña e2e-20261201-151942-dde3f3d2)](#números-canónicos-para-citar-campaña-e2e-20261201-151942-dde3f3d2)

## Contenido

| Documento | Qué contiene |
|---|---|
| [presentation-outline.md](presentation-outline.md) | Esquema diapositiva a diapositiva con los datos reales del proyecto |
| [demo-script.md](demo-script.md) | Guion de la demo en vivo: qué mostrar, en qué orden, qué decir |
| [offline-demo.md](offline-demo.md) | Plan B sin red/servicios: capturas, informe estático, dataset replay |
| [rehearsal-checklist.md](rehearsal-checklist.md) | Checklist de ensayos y estado de preparación |
| `slides/TFM_defensa_slides.pptx` | **Deck final generado** (13 diapositivas, 16:9) — en `/soar-ransomware-lab/media/` |
| `reports/demo/demo_video_v2/TFM_demo_narrado.mp4` | **Vídeo narrado** (voz es-ES + subtítulos .srt, 3:23, h264+aac) — 10 escenas con tarjetas explicativas |
| `reports/demo/demo_video/TFM_demo_respaldo.mp4` | Vídeo de respaldo silencioso (1:56) — `.webm` fuente también disponible |

## Generar / regenerar

```bash
python scripts/demo/gen_defense_slides.py       # deck pptx (docs/demo/slides/)
python scripts/demo/record_demo_video.py        # vídeo silencioso (reports/demo/demo_video/)
python scripts/demo/record_demo_video_v2.py     # vídeo narrado (reports/demo/demo_video_v2/)
```

`record_demo_video_v2.py` genera la narración TTS por escena
(edge-tts, voz `es-ES-ElviraNeural`), graba cada escena en su propio
contexto de Playwright esperando lo necesario para cubrir el audio, y
ensambla con ffmpeg: `TFM_demo_narrado.mp4` (voz + imagen) y
`TFM_demo_narrado.srt` (subtítulos). Escenas: portada → Grafana →
informe E2E → web-management → **alerta maliciosa en vivo** → workflow
Shuffle → caso TheHive → resultados → reproducibilidad → cierre.

`record_demo_video.py` recorre: portada → Grafana (login SSO/admin) →
informe E2E en docs-site → web-management (login) → alerta maliciosa en
vivo → Shuffle UI (login) → TheHive (login) → cierre. Credenciales desde
`.env.full` (nunca impresas). Requiere `make up` + `make health`.

## Vídeo de la demo (narrado)

Recorrido del sistema en vivo con narración en español y subtítulos:
portada → Grafana → informe E2E → web-management → **alerta maliciosa
real** → workflow Shuffle → caso TheHive → resultados → cierre.

<video controls preload="metadata" width="100%" style="border-radius:8px;background:#000">
  <source src="/soar-ransomware-lab/media/TFM_demo_narrado.mp4" type="video/mp4" />
  <track kind="subtitles" src="/soar-ransomware-lab/media/TFM_demo_narrado.srt" srcLang="es" label="Español" default />
  Tu navegador no soporta vídeo HTML5.
</video>

Descargas directas (estáticas, copiar URL):
`/soar-ransomware-lab/media/TFM_demo_narrado.mp4` ·
`/soar-ransomware-lab/media/TFM_defensa_slides.pptx` ·
`/soar-ransomware-lab/media/TFM_demo_narrado.srt`

## Estado de preparación

| Elemento | Estado | Evidencia |
|---|---|---|
| Diapositivas (esquema) | ✅ | `presentation-outline.md` |
| Deck final (pptx) | ✅ generado | `slides/TFM_defensa_slides.pptx` (13 slides) |
| Guion de demo | ✅ | `demo-script.md` |
| Vídeo narrado | ✅ generado | `reports/demo/demo_video_v2/TFM_demo_narrado.mp4` (9.3 MB, h264+aac, voz es-ES) + `.srt` |
| Vídeo de respaldo | ✅ grabado | `reports/demo/demo_video/TFM_demo_respaldo.mp4` (5 MB, h264) |
| Demo en vivo verificada | pendiente | ensayo 1 |
| Demo offline preparada | borrador | `offline-demo.md` |
| Ensayos | 0/N | `rehearsal-checklist.md` |

## Números canónicos para citar (campaña e2e-20261201-151942-dde3f3d2)

Usar las cifras de `reports/e2e/e2e_report.md` (campaña E2E) y
`reports/experiments/kpi-analysis.md` (análisis estadístico, n=728):

- **E2E report**: 48/48 TCs, 440/440 tests, 368 alertas, 432 workflows
  FINISHED, 376 casos TheHive, 7/7 objetivos TFM.
- **MTTR (informe E2E, n=359)**: media 29.71 s · P50 14.21 s ·
  P90 72.57 s · P95 134.57 s → −99.2 % vs baseline 3600 s.
- **MTTR (kpi-analysis, n=728)**: media 65.51 s, IC95% [57.85, 73.46] s;
  mediana 24.28 s; P90 169.90 s → −98.2 %, speedup ≈ 55×.
- Sensibilidad del baseline: {900..7200 s} → mejora 92.7 %–99.1 %.
- Mutation score detected: 100 % (6518 mutantes; killed-only 72.2 % —
  citar ambas cifras con la explicación de timeouts).
- Dataset público anonimizado: `datasets/soar-ransomware-alerts-v1.jsonl`
  (100 alertas, seed publicada).