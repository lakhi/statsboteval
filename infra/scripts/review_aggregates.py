#!/usr/bin/env python3
"""Review gate (D-37): compare a candidate aggregates document with what is live.

Run it between `run-weekly --out FILE` and `04_publish_production.sh --from FILE`. It reads
only published-shape documents (aggregate cells, every one already floored), so it prints
nothing a reader of the live dashboard could not already see; withheld cells print as "—".

    python3 infra/scripts/review_aggregates.py pipeline/data/aggregates-review-YYYYMMDD.json
    python3 infra/scripts/review_aggregates.py CANDIDATE --live pipeline/data/aggregates-live-….json

Without --live it fetches the public API and saves that copy next to the candidate, as
aggregates-live-<UTC date>.json, so the comparison is reproducible afterwards.

Exit status 0 means the earlier semesters and every earlier week are unchanged, so only
the windows that should move did. Exit 1 means something moved that a weekly refresh does
not move on its own. That is a STOP until it is explained (a roster correction that relabels
past sessions, say), not proof of a bug. The numbers it prints for the moving windows still
need reading: the script checks only where change happened, never whether it makes sense.

Stdlib only, so it runs with any python3; it lives here rather than in a scratchpad
because a scratchpad does not survive between sessions.
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

LIVE_URL = "https://statsboteval.azurewebsites.net/api/v1/aggregates"


def canon(x) -> str:
    return json.dumps(x, sort_keys=True)


def diff_paths(a, b, path: str = "", out: list | None = None) -> list:
    out = [] if out is None else out
    if type(a) is not type(b):
        out.append((path, a, b))
    elif isinstance(a, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                out.append((f"{path}.{k}", a.get(k, "<absent>"), b.get(k, "<absent>")))
            else:
                diff_paths(a[k], b[k], f"{path}.{k}", out)
    elif isinstance(a, list):
        if len(a) != len(b):
            out.append((f"{path}[len]", len(a), len(b)))
        for i, (x, y) in enumerate(zip(a, b)):
            diff_paths(x, y, f"{path}[{i}]", out)
    elif a != b:
        out.append((path, a, b))
    return out


def cell(c):
    if not isinstance(c, dict):
        return c
    return c.get("value") if c.get("status") == "ok" else "—"


def anchors(doc) -> set[str]:
    """The semester the Recent slices hang off (D-57). It is still collecting weeks."""
    return {w["parent_window_id"] for w in doc["windows"] if w.get("kind") == "semester_slice"}


def walk(x, acc: Counter) -> None:
    if isinstance(x, dict):
        if x.get("status") in ("ok", "suppressed"):
            acc[x["status"]] += 1
            return
        for v in x.values():
            walk(v, acc)
    elif isinstance(x, list):
        for v in x:
            walk(v, acc)


def fetch_live(dest_dir: Path) -> Path:
    req = urllib.request.Request(LIVE_URL, headers={"User-Agent": "statsboteval-review"})
    with urllib.request.urlopen(req, timeout=120) as resp:  # F1 cold start can take ~30 s
        body = resp.read()
    path = dest_dir / f"aggregates-live-{datetime.now(timezone.utc):%Y%m%d}.json"
    path.write_bytes(body)
    return path


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("candidate", type=Path)
    ap.add_argument("--live", type=Path, help="a saved live document (default: fetch the API)")
    args = ap.parse_args()

    live_path = args.live or fetch_live(args.candidate.parent)
    live = json.loads(live_path.read_text(encoding="utf-8"))
    new = json.loads(args.candidate.read_text(encoding="utf-8"))
    problems: list[str] = []

    print(f"live      {live_path}  generated {live['generated_at']}")
    print(f"candidate {args.candidate}  generated {new['generated_at']}")
    print(f"schema {live['schema_version']} -> {new['schema_version']} | data_through "
          f"{live['data_through_week']} -> {new['data_through_week']} | provenance "
          f"{new['data_provenance']} | labels {new.get('label_versions')}")
    if new["data_provenance"] != "production":
        problems.append(f"candidate provenance is {new['data_provenance']!r}")
    if new["data_through_week"] < live["data_through_week"]:
        problems.append("candidate ends before the live document (axis went backwards)")
    if new["schema_version"] != live["schema_version"]:
        print("  NOTE: schema changed. This publish needs the code half too (go-live §4).")

    lw = {w["id"]: w for w in live["windows"]}
    nw = {w["id"]: w for w in new["windows"]}
    moving = anchors(live) | anchors(new)
    frozen = [wid for wid, w in nw.items() if w["kind"] == "semester" and wid in lw and wid not in moving]
    print(f"windows {list(lw)} -> {list(nw)}")
    print(f"frozen (must be identical): {frozen} | anchor semester(s) still moving: {sorted(moving)}")

    print("\n== window registry ==")
    for wid in nw:
        if wid not in lw:
            print(f"  {wid}: NEW")
        elif canon(lw[wid]) != canon(nw[wid]):
            changes = diff_paths(lw[wid], nw[wid])
            print(f"  {wid}: {changes[:6]}")
            if wid in frozen:
                problems.append(f"frozen window registry {wid} changed")
    for wid in lw:
        if wid not in nw:
            print(f"  {wid}: DROPPED")

    le = (live.get("enrollment") or {}).get("per_window", {})
    ne = (new.get("enrollment") or {}).get("per_window", {})
    print("\n== enrolled totals ==")
    for wid in sorted(set(le) | set(ne)):
        if canon(le.get(wid)) != canon(ne.get(wid)):
            print(f"  {wid}: {le.get(wid)} -> {ne.get(wid)}")
    print("  (no other change)")
    fd = diff_paths(live["footnotes"], new["footnotes"])
    print(f"\n== footnote registry == {fd if fd else 'unchanged'}")

    print("\n== frozen windows, every section ==")
    bad = 0
    for name, sec in new["sections"].items():
        if not isinstance(sec, dict) or "per_window" not in sec:
            continue
        lsec = live["sections"].get(name) or {}
        for wid in frozen:
            a, b = lsec.get("per_window", {}).get(wid), sec["per_window"].get(wid)
            if canon(a) != canon(b):
                bad += 1
                print(f"  {name}.{wid}: DIFF e.g. {diff_paths(a, b)[:4]}")
    print(f"  sections differing on frozen windows: {bad}")
    if bad:
        problems.append(f"{bad} section(s) changed on a frozen semester")

    print("\n== weekly series: earlier weeks must be identical, new weeks appended ==")
    tu_a, tu_b = live["sections"]["temporal_usage"], new["sections"]["temporal_usage"]
    series = [("all", tu_a.get("weekly") or {}, tu_b.get("weekly") or {})]
    for lv in tu_b.get("weekly_by_status") or {}:
        series.append((lv, (tu_a.get("weekly_by_status") or {}).get(lv, {}), tu_b["weekly_by_status"][lv]))
    for label, sa, sb in series:
        for measure in sb:
            x = (sa.get(measure) or {}).get("series", [])
            y = sb[measure]["series"]
            same = all(canon(p) == canon(q) for p, q in zip(x, y))
            appended = [(r["week"], cell(r["cell"])) for r in y[len(x):]]
            print(f"  {label}.{measure}: {len(x)} -> {len(y)} weeks | earlier identical {same} | appended {appended}")
            if not same:
                problems.append(f"earlier weeks changed in {label}.{measure}")

    print("\n== headline totals (usage_context) ==")
    for wid in nw:
        t = new["sections"]["usage_context"]["per_window"][wid]["totals"]
        old = live["sections"]["usage_context"]["per_window"].get(wid, {}).get("totals")
        keys = [k for k in t if isinstance(t[k], dict) and "status" in t[k]]
        now = {k: cell(t[k]) for k in keys}
        was = {k: cell(old[k]) for k in keys} if old else None
        print(f"  {wid}: {now}" + (f"\n      was {was}" if was and was != now else ""))

    print("\n== by program level, windows that moved (— = withheld) ==")
    for wid in nw:
        if wid in frozen:
            continue
        bs = new["sections"]["usage_context"]["per_window"][wid].get("by_status") or {}
        old_bs = live["sections"]["usage_context"]["per_window"].get(wid, {}).get("by_status") or {}
        for lv, sl in bs.items():
            now = {k: cell(v) for k, v in sl.items() if isinstance(v, dict) and "status" in v}
            was = {k: cell(v) for k, v in (old_bs.get(lv) or {}).items() if isinstance(v, dict) and "status" in v}
            print(f"  {wid}.{lv}: {now}" + (f"\n      was {was}" if was and was != now else ""))

    print("\n== cells published / withheld per window ==")
    for wid in nw:
        acc = Counter()
        for sec in new["sections"].values():
            if isinstance(sec, dict) and "per_window" in sec:
                walk(sec["per_window"].get(wid), acc)
        print(f"  {wid}: ok={acc['ok']} suppressed={acc['suppressed']}")

    if problems:
        print("\nREVIEW: STOP. Explain each of these before publishing:")
        for p in problems:
            print(f"  - {p}")
        return 1
    print("\nREVIEW: frozen semesters and earlier weeks unchanged. Read the moving windows above, then publish.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
