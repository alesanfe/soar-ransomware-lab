#!/usr/bin/env python3
"""Assemble the reproducible audit pack (EPIC A.2).

Collects REAL generated artifacts — never fabricates content — and
emits ``audit-pack/`` with a fixed layout:

    audit-pack/
    ├── audit.pdf              (matplotlib PdfPages, in-container)
    ├── evidence.json          (score_evidence output)
    ├── test-report.html       (test_summary)
    ├── mutation-report.html   (mutmut summary + report)
    ├── performance-report.html(test_perf_report aggregation)
    ├── dr-report.html         (latest drill evidence doc)
    ├── security-report.html   (security evidence doc + scans)
    └── manifest.json          (source map — what fed each artifact)

HTML entries are the real report contents wrapped in a minimal shell
with generation timestamp and source path for traceability. If a source
artifact is missing the pack says so explicitly — an absent section is
honest evidence, not a failure to hide.

Usage:
    python scripts/reports/build_audit_pack.py [--out audit-pack]
"""

from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
OUT_DEFAULT = ROOT / "audit-pack"

SHELL = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>{title} — SOAR Lab audit pack</title>
<style>
 body{{font-family:system-ui,sans-serif;max-width:1100px;margin:2em auto;padding:0 1em;color:#1a1a1a}}
 pre{{background:#f6f8fa;padding:1em;overflow-x:auto;white-space:pre-wrap}}
 table{{border-collapse:collapse}} td,th{{border:1px solid #ccc;padding:4px 10px}}
 .meta{{color:#666;font-size:.85em;border-bottom:1px solid #ddd;padding-bottom:.5em}}
 h1{{font-size:1.4em}}
</style></head><body>
<h1>{title}</h1>
<p class="meta">Generated {ts}Z · source: <code>{src}</code></p>
{body}
</body></html>
"""


def _md_to_html(text: str) -> str:
    """Minimal markdown renderer — headings, tables, lists, code fences.

    Enough for this project's report style; keeps the audit pack
    dependency-free.
    """
    lines = text.splitlines()
    out: list[str] = []
    in_code = False
    in_table = False
    buf: list[str] = []
    for ln in lines:
        if ln.strip().startswith("```"):
            if in_code:
                out.append(f"<pre>{html.escape(chr(10).join(buf))}</pre>")
                buf, in_code = [], False
            else:
                in_code = True
                buf = []
            continue
        if in_code:
            buf.append(ln)
            continue
        if ln.strip().startswith("|"):
            cells = [c.strip() for c in ln.strip().strip("|").split("|")]
            if all(re.fullmatch(r":?-{2,}:?", c or "-") for c in cells):
                continue  # separator row
            tag = "th" if not in_table else "td"
            if not in_table:
                out.append("<table>")
                in_table = True
            out.append(
                "<tr>" + "".join(f"<{tag}>{html.escape(c)}</{tag}>" for c in cells) + "</tr>"
            )
            continue
        if in_table:
            out.append("</table>")
            in_table = False
        s = ln.strip()
        if s.startswith("#"):
            lvl = min(len(s) - len(s.lstrip("#")) + 1, 6)
            out.append(f"<h{lvl}>{html.escape(s.lstrip('# '))}</h{lvl}>")
        elif s.startswith(("- ", "* ")):
            out.append(f"<li>{html.escape(s[2:])}</li>")
        elif s:
            out.append(f"<p>{html.escape(s)}</p>")
    if in_code:
        out.append(f"<pre>{html.escape(chr(10).join(buf))}</pre>")
    if in_table:
        out.append("</table>")
    return "\n".join(out)


def _write_html(out: Path, title: str, src: Path | None, body: str) -> bool:
    """Write an HTML report. Returns True if a real source fed it."""
    if src is None or not src.exists():
        out.write_text(
            SHELL.format(
                title=title,
                ts=datetime.now(UTC).isoformat(timespec="seconds"),
                src="(missing)",
                body="<p><strong>Source artifact not generated.</strong> "
                "Run the corresponding make target before assembling the pack.</p>",
            ),
            encoding="utf-8",
        )
        return False
    text = src.read_text(encoding="utf-8", errors="replace")
    rendered = _md_to_html(text) if src.suffix in (".md", ".txt") else ""
    if not rendered:
        rendered = f"<pre>{html.escape(text)}</pre>"
    out.write_text(
        SHELL.format(
            title=title,
            ts=datetime.now(UTC).isoformat(timespec="seconds"),
            src=str(src.relative_to(ROOT)),
            body=rendered,
        ),
        encoding="utf-8",
    )
    return True


def _latest(glob_pat: str) -> Path | None:
    files = sorted(ROOT.glob(glob_pat))
    return files[-1] if files else None


def _write_pdf(out: Path, lines: list[str]) -> bool:
    """Render the audit summary as a real PDF via matplotlib PdfPages.

    Returns False when matplotlib is unavailable (host python); the
    caller documents that instead of shipping a fake file.
    """
    try:
        from matplotlib.backends.backend_pdf import PdfPages
        import matplotlib.pyplot as plt
    except ImportError:
        return False
    with PdfPages(out) as pdf:
        fig = plt.figure(figsize=(8.27, 11.69))  # A4
        fig.text(0.05, 0.97, "SOAR Ransomware Lab — Audit Pack", fontsize=13, weight="bold")
        fig.text(
            0.05,
            0.945,
            f"Generated {datetime.now(UTC).isoformat(timespec='seconds')}Z",
            fontsize=8,
            color="gray",
        )
        y = 0.91
        for ln in lines:
            fig.text(0.05, y, ln[:110], fontsize=7.5, family="monospace")
            y -= 0.0135
            if y < 0.04:
                pdf.savefig(fig)
                fig = plt.figure(figsize=(8.27, 11.69))
                y = 0.95
        pdf.savefig(fig)
        plt.close(fig)
    return True


def _audit_lines(manifest: dict[str, str | None] | None = None) -> list[str]:
    """Summary lines for audit.pdf from real artifacts."""
    ev = ROOT / "reports/validation/evidence-score.json"
    ctx_path = ROOT / "reports/audit/audit_context.json"
    lines = [
        f"Audit context: {ctx_path.relative_to(ROOT) if ctx_path.exists() else 'missing'}",
        "",
    ]
    if ev.exists():
        summ = json.loads(ev.read_text()).get("summary", {})
        lines += [
            "EVIDENCE SCORE",
            f"  mean_score      : {summ.get('mean_score')}",
            f"  score_ci95      : ±{summ.get('score_ci95')}",
            f"  packages        : {summ.get('packages')}",
            f"  pass_rate       : {summ.get('pass_rate_counted')}",
            f"  verdict         : {summ.get('verdict')}",
            f"  tiers           : {summ.get('tiers')}",
            f"  gates_failed    : {summ.get('gates_failed')}",
            "",
        ]
    if manifest:
        lines.append("PACK CONTENTS (manifest)")
        for k, v in manifest.items():
            lines.append(f"  {k:26s} <- {v or 'MISSING'}")
    return lines


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=str(OUT_DEFAULT))
    ap.add_argument(
        "--pdf-out",
        default=None,
        help="Emit ONLY audit.pdf to this path (used inside the container,"
        " where matplotlib exists but host report paths don't).",
    )
    args = ap.parse_args()
    if args.pdf_out:
        ok = _write_pdf(Path(args.pdf_out), _audit_lines())
        print(f"audit.pdf -> {args.pdf_out} ({'ok' if ok else 'matplotlib missing'})")
        return 0 if ok else 1
    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)

    manifest: dict[str, str | None] = {}
    missing: list[str] = []

    # evidence.json — straight copy of the scorer output.
    ev = ROOT / "reports/validation/evidence-score.json"
    if ev.exists():
        shutil.copy2(ev, outdir / "evidence.json")
        manifest["evidence.json"] = str(ev.relative_to(ROOT))
    else:
        (outdir / "evidence.json").write_text(
            json.dumps({"error": "score_evidence.py not run yet"}), encoding="utf-8"
        )
        manifest["evidence.json"] = None
        missing.append("evidence-score")

    pages = [
        ("test-report.html", "Test report", ROOT / "reports/test-summary/summary.md"),
        ("mutation-report.html", "Mutation report", ROOT / "reports/mutmut/mutation_report.md"),
        ("performance-report.html", "Performance report", ROOT / "reports/perf/test-perf-latest.json"),
        ("dr-report.html", "DR drill report", _latest("docs/evidence/dr/*.md")),
        ("security-report.html", "Security report", _latest("docs/evidence/security/*.md")),
    ]
    for fname, title, src in pages:
        ok = _write_html(outdir / fname, title, src, "")
        manifest[fname] = str(src.relative_to(ROOT)) if src and src.exists() else None
        if not ok:
            missing.append(fname)

    # audit.pdf — summary lines from the real artifacts. When the PDF
    # already exists but matplotlib is absent (host run after a
    # container-run), keep it and mark it pre-generated rather than
    # clobbering a valid artifact.
    pdf_path = outdir / "audit.pdf"
    pdf_ok = _write_pdf(pdf_path, _audit_lines(manifest)) or pdf_path.exists()
    manifest["audit.pdf"] = "generated" if pdf_ok else None
    if not pdf_ok:
        missing.append("audit.pdf (needs matplotlib — run inside soar_api)")

    manifest["_generated"] = datetime.now(UTC).isoformat(timespec="seconds")
    manifest["_missing"] = ", ".join(missing) if missing else "none"
    (outdir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"audit-pack -> {outdir}")
    print(f"  missing sources: {manifest['_missing']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
