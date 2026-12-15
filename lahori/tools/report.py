#!/usr/bin/env python3
"""
Turn test-round notes into evidence.

    python lahori/tools/report.py

Reads
  lahori/testing/annoyance_log.csv   one row per annoying suggestion seen in a test round
  lahori/data/fixes.csv              what you changed
  lahori/data/regression_cases.csv   the retest for each fix
Writes
  lahori/evidence/round-N-summary.md     one per round: who tested, what annoyed them, what was fixed
  lahori/evidence/fixed_suggestions.md   the list of fixed suggestions, each with its retest result

It also checks the paper trail: every note marked "fixed" points to a real fix, every fix has at
least one retest case, and every retest passes. Exit code 1 if anything is missing or failing.
Run build_dictionary.py first so the retests use the current fixes.
"""

import argparse
import csv
import datetime
import io
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check  # noqa: E402  (same folder)

ROOT = check.ROOT
LAHORI = check.LAHORI

CATEGORIES = {
    "wrong_fix": "Suggested or bolded the wrong word",
    "missing_word": "Their spelling was not suggested",
    "bad_order": "Right word, but too far down the list",
    "wrong_language": "Pushed one language's spelling",
    "offensive": "Rude or embarrassing suggestion",
    "other": "Other",
}
SEVERITY = {"1": "minor", "2": "annoying", "3": "made them stop or retype"}
STATUSES = {"open", "fixed", "wontfix", "duplicate"}


def read_csv(path):
    if not path.exists():
        return []
    text = path.read_text(encoding="utf-8-sig")
    lines = [l for l in text.splitlines() if l.strip() and not l.lstrip().startswith("#")]
    rows = list(csv.DictReader(io.StringIO("\n".join(lines))))
    return [{(k or "").strip().lower(): (v or "").strip() for k, v in r.items()} for r in rows]


def md_cell(s):
    return (s or "").replace("|", "\\|").replace("\n", " ") or "-"


def run_cases(dict_path, cases_path):
    check.compile_engine()
    cmd = [check.find_tool("java"), "-Dfile.encoding=UTF-8", "-cp", str(check.BUILD), "LahoriCheck",
           "cases", str(dict_path), str(cases_path)]
    out = subprocess.run(cmd, capture_output=True, text=True).stdout
    result = {}
    for line in out.splitlines():
        m = re.match(r"(PASS|FAIL) (\S+) ", line)
        if m:
            result[m.group(2)] = (m.group(1), line[5:])
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--log", type=Path, default=LAHORI / "testing" / "annoyance_log.csv")
    ap.add_argument("--fixes", type=Path, default=LAHORI / "data" / "fixes.csv")
    ap.add_argument("--cases", type=Path, default=check.CASES)
    ap.add_argument("--dict", type=Path, default=check.DICT)
    ap.add_argument("--out", type=Path, default=LAHORI / "evidence")
    args = ap.parse_args()

    notes = read_csv(args.log)
    fixes = read_csv(args.fixes)
    cases = read_csv(args.cases)
    problems = []

    fix_ids = {f.get("fix_id") for f in fixes}
    cases_by_fix = defaultdict(list)
    for c in cases:
        cases_by_fix[c.get("fix_id", "")].append(c.get("case_id", ""))
    notes_by_fix = defaultdict(list)

    for n in notes:
        nid = n.get("note_id") or "?"
        status = n.get("status", "").lower() or "open"
        if status not in STATUSES:
            problems.append(f"note {nid}: status '{status}' should be one of {sorted(STATUSES)}")
        if n.get("category") and n["category"] not in CATEGORIES:
            problems.append(f"note {nid}: category '{n['category']}' should be one of {sorted(CATEGORIES)}")
        if not re.fullmatch(r"[PF]\d{2,3}", n.get("participant", "")):
            problems.append(f"note {nid}: participant should be a code like P07 (tester) or F12 (form), not a name")
        for fid in [x.strip() for x in n.get("fix_id", "").split(";") if x.strip()]:
            notes_by_fix[fid].append(n)
            if fid not in fix_ids:
                problems.append(f"note {nid}: fix_id {fid} is not in fixes.csv")
        if status == "fixed" and not n.get("fix_id"):
            problems.append(f"note {nid}: marked fixed but has no fix_id")
    for f in fixes:
        if not cases_by_fix.get(f.get("fix_id")):
            problems.append(f"fix {f.get('fix_id')}: no retest case in regression_cases.csv")

    results = run_cases(args.dict, args.cases) if cases else {}
    for cid, (state, line) in results.items():
        if state == "FAIL":
            problems.append(f"retest failing: {line}")

    args.out.mkdir(parents=True, exist_ok=True)
    today = datetime.date.today().isoformat()
    written = []

    # ---- one summary per round ----
    rounds = sorted({n.get("round") for n in notes if n.get("round")} | {f.get("round") for f in fixes if f.get("round")},
                    key=lambda r: (len(r), r))
    for rnd in rounds:
        rn = [n for n in notes if n.get("round") == rnd]
        rf = [f for f in fixes if f.get("round") == rnd]
        people = sorted({n.get("participant") for n in rn if n.get("participant")})
        dates = sorted({n.get("date") for n in rn if n.get("date")})
        cat = Counter(n.get("category") or "other" for n in rn)
        sev = Counter(n.get("severity") or "?" for n in rn)
        st = Counter((n.get("status") or "open").lower() for n in rn)
        o = io.StringIO()
        o.write(f"# Test round {rnd} - summary\n\n")
        o.write(f"Generated {today} by `lahori/tools/report.py` from `testing/annoyance_log.csv` and `data/fixes.csv`.\n\n")
        o.write("| | |\n|---|---|\n")
        o.write(f"| Dates | {', '.join(dates) or '-'} |\n")
        o.write(f"| Participants with notes | {len(people)} ({', '.join(people) or '-'}) |\n")
        o.write(f"| Annoying suggestions noted | {len(rn)} |\n")
        o.write(f"| Fixed / won't fix / duplicate / open | {st['fixed']} / {st['wontfix']} / {st['duplicate']} / {st['open']} |\n")
        o.write(f"| Fixes made this round | {len(rf)} |\n\n")
        o.write("## What annoyed people\n\n| Category | Notes |\n|---|---|\n")
        for k, v in cat.most_common():
            o.write(f"| {CATEGORIES.get(k, k)} | {v} |\n")
        o.write("\n| Severity | Notes |\n|---|---|\n")
        for k in sorted(sev):
            o.write(f"| {SEVERITY.get(k, k)} | {sev[k]} |\n")
        o.write("\n## Notes\n\n| Note | Who | Typed | Shown | Wanted | Category | Sev. | Status | Fix |\n")
        o.write("|---|---|---|---|---|---|---|---|---|\n")
        for n in rn:
            o.write("| " + " | ".join(md_cell(n.get(k)) for k in
                    ("note_id", "participant", "typed_word", "suggestion_shown", "wanted", "category",
                     "severity", "status", "fix_id")) + " |\n")
        still_open = [n for n in rn if (n.get("status") or "open").lower() == "open"]
        if still_open:
            o.write(f"\n**Still open:** {', '.join(n.get('note_id', '?') for n in still_open)}\n")
        path = args.out / f"round-{rnd}-summary.md"
        path.write_text(o.getvalue(), encoding="utf-8")
        written.append(path)

    # ---- list of fixed suggestions ----
    o = io.StringIO()
    o.write("# Fixed suggestions\n\n")
    o.write(f"Generated {today} by `lahori/tools/report.py`. Each fix came from test-round notes and has a "
            "retest case that runs on every check, so a later change cannot quietly bring the problem back.\n\n")
    passing = sum(1 for s, _ in results.values() if s == "PASS")
    o.write(f"Retests: {passing} of {len(results)} passing.\n\n")
    o.write("| Fix | Round | Date | What annoyed testers | Reported by | Change | Retest |\n")
    o.write("|---|---|---|---|---|---|---|\n")
    for f in fixes:
        fid = f.get("fix_id", "")
        linked = notes_by_fix.get(fid, [])
        seen = "; ".join(sorted({f"{n.get('typed_word') or '(word withheld)'} -> {n.get('suggestion_shown') or '?'}"
                                 for n in linked})) or md_cell(f.get("reason"))
        who = len({n.get("participant") for n in linked})
        change = f"{f.get('action')} {f.get('word')}" + (f" -> {f.get('target')}" if f.get("target") else "") \
                 + (f" (count {f.get('count')})" if f.get("count") else "")
        retest = ", ".join(f"{cid} {results.get(cid, ('not run',))[0]}" for cid in cases_by_fix.get(fid, [])) or "MISSING"
        o.write(f"| {md_cell(fid)} | {md_cell(f.get('round'))} | {md_cell(f.get('date'))} | {md_cell(seen)} | "
                f"{who or '-'} | {md_cell(change)} | {retest} |\n")
    if not fixes:
        o.write("| - | - | - | No fixes yet | - | - | - |\n")
    path = args.out / "fixed_suggestions.md"
    path.write_text(o.getvalue(), encoding="utf-8")
    written.append(path)

    for p in written:
        print("wrote", p.relative_to(ROOT) if p.is_relative_to(ROOT) else p)
    if problems:
        print(f"\n{len(problems)} problem(s) in the paper trail:")
        for p in problems:
            print("  -", p)
        sys.exit(1)
    print("\nPaper trail complete: every fixed note has a fix, every fix has a passing retest.")


if __name__ == "__main__":
    main()
