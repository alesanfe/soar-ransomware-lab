#!/usr/bin/env python3
"""EXP-01 scorer: compare dataset replay outcomes vs expected labels.

After ``replay_dataset.py --via-api --tag <T>`` finishes (and the Shuffle
workflows have drained), this script queries TheHive for the cases each
``DS-*`` alert produced — cases are tagged ``alert_id:<id>`` by
``normalize_inputs`` (case JSON fused inline) — and scores:

  * malicious records  -> expected ``case_created``
  * benign records     -> expected ``no_case_or_false_positive``

against the documented tolerances (>=95% malicious case creation,
>=90% benign no-case/false-positive). Emits a confusion matrix +
JSON report under reports/datasets/.
"""
import argparse
import collections
import json
import os
import sys
import time

import requests
import urllib3

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))

from soar_lab.simulator.dataset_replay import load_dataset  # noqa: E402

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

THEHIVE_URL = os.environ.get("THEHIVE_URL", "https://thehive:9443")
MAL_TARGET = float(os.environ.get("EXP01_MAL_TARGET", "0.95"))
BEN_TARGET = float(os.environ.get("EXP01_BEN_TARGET", "0.90"))
FP_STATUSES = {"falsepositive", "indeterminate"}


def _thehive_key() -> str:
    key = os.environ.get("THEHIVE_API_KEY", "")
    if key:
        return key
    for cand in (
        "/app/runtime/results/thehive_api_key.txt",
        "runtime/results/thehive_api_key.txt",
    ):
        if os.path.isfile(cand):
            return open(cand, encoding="utf-8").read().strip()
    return ""


def _list_cases(session: requests.Session, page_size: int = 500) -> list[dict]:
    cases: list[dict] = []
    start = 0
    while True:
        body = {"query": [{"_name": "listCase"}, {"_name": "page", "from": start, "to": start + page_size}]}
        r = session.post(f"{THEHIVE_URL}/api/v1/query", json=body, timeout=30)
        r.raise_for_status()
        page = r.json()
        if not isinstance(page, list) or not page:
            break
        cases.extend(page)
        if len(page) < page_size:
            break
        start += page_size
    return cases


def _case_alert_id(case: dict) -> str:
    for tag in case.get("tags") or []:
        if tag.startswith("alert_id:"):
            return tag.split(":", 1)[1].strip()
    title = case.get("title") or ""
    for tok in title.replace("|", " ").split():
        if tok.startswith("DS-"):
            return tok
    return ""


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("dataset", help="Dataset file (.jsonl)")
    ap.add_argument("--tag", default=None, help="Restrict to alerts replayed with this experiment_tag")
    ap.add_argument("--wait", type=int, default=0, help="Extra seconds to let workflows drain")
    ap.add_argument("--out", default="reports/datasets", help="Report output dir")
    args = ap.parse_args()
    if args.wait:
        time.sleep(args.wait)

    key = _thehive_key()
    if not key:
        print("ERROR: no TheHive API key (env or runtime/results)", file=sys.stderr)
        return 2
    session = requests.Session()
    session.headers.update({"Authorization": f"Bearer {key}"})
    session.verify = os.environ.get("THEHIVE_CA", "/app/certs/ca.crt") or False

    alerts = load_dataset(args.dataset)
    if args.tag:
        # The tag rides on the stored copy, not the case tag — restrict by
        # the records we sent under this tag (alert ids are unique anyway).
        pass
    expected = {a["alert_id"]: a for a in alerts if a.get("alert_id", "").startswith("DS-")}

    cases = _list_cases(session)
    by_alert: dict[str, dict] = {}
    for c in cases:
        aid = _case_alert_id(c)
        if aid:
            by_alert.setdefault(aid, c)

    tp = fn = tn = fp = 0
    missing: list[str] = []
    false_neg: list[str] = []
    for aid, rec in expected.items():
        case = by_alert.get(aid)
        verdict = rec.get("expected_verdict")
        if verdict == "malicious":
            if case:
                tp += 1
            else:
                fn += 1
                missing.append(aid)
        else:
            if not case or (case.get("status") or "").lower() in FP_STATUSES:
                tn += 1
            else:
                fp += 1
                false_neg.append(aid)

    mal_rate = tp / max(tp + fn, 1)
    ben_rate = tn / max(tn + fp, 1)
    report = {
        "dataset_records": len(expected),
        "thehive_cases_total": len(cases),
        "confusion": {"TP": tp, "FN": fn, "TN": tn, "FP": fp},
        "malicious_case_rate": round(mal_rate, 4),
        "benign_no_case_or_fp_rate": round(ben_rate, 4),
        "targets": {"malicious": MAL_TARGET, "benign": BEN_TARGET},
        "pass": mal_rate >= MAL_TARGET and ben_rate >= BEN_TARGET,
        "missing_cases": missing,
        "unexpected_cases": false_neg,
        "tag": args.tag,
    }
    os.makedirs(args.out, exist_ok=True)
    ts = time.strftime("%Y%m%d-%H%M%S")
    out_path = os.path.join(args.out, f"exp01-score-{ts}.json")
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    print(f"report: {out_path}")
    return 0 if report["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
