#!/usr/bin/env python3
"""
Turn feedback from users into evidence/feedback.md.

    python lahori/tools/import_feedback.py

Reads (either can be missing):
  lahori/feedback/form_responses.csv   Google Forms → Responses → ⋮ → Download responses (.csv), saved here
  lahori/feedback/messages.csv         messages people sent you directly (WhatsApp, Instagram, in person),
                                       copied in only with their permission
Writes:
  lahori/evidence/feedback.md

Privacy rules this script enforces:
  - form rows count only if the consent question (the first column mentioning "agree") says "Yes"
  - columns that look personal (email, name, phone, username, address) are dropped, with a warning
  - a message row counts only if its `permission` column is "yes"
  - nobody is named: form answers get codes F01, F02 ...; messages keep the code you gave them (M01 ...)
"""

import csv
import datetime
import io
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FEEDBACK = ROOT / "lahori" / "feedback"
OUT = ROOT / "lahori" / "evidence" / "feedback.md"
PERSONAL = re.compile(r"e-?mail|\bname\b|phone|number|username|address|whatsapp|instagram|contact", re.I)
OPEN_QUESTION = re.compile(r"describe|push|spelling you use|never suggests|why|comment|anything else|better for you|improve|suggestion", re.I)


def rows_of(path):
    if not path.exists():
        return None
    text = path.read_text(encoding="utf-8-sig")
    lines = [l for l in text.splitlines() if l.strip() and not l.lstrip().startswith("#")]
    return list(csv.DictReader(io.StringIO("\n".join(lines))))


def md(s):
    return (s or "").replace("|", "\\|").replace("\n", " ").strip()


def main():
    out = io.StringIO()
    out.write("# Feedback from users\n\n")
    out.write(f"Generated {datetime.date.today().isoformat()} by `lahori/tools/import_feedback.py`. "
              "Only feedback given with consent is counted. No names, emails or phone numbers are kept.\n\n")
    warnings = []

    # ---- feedback form ----
    form = rows_of(FEEDBACK / "form_responses.csv")
    out.write("## Feedback form\n\n")
    if form is None:
        out.write("No responses yet. Save the form's CSV download as `lahori/feedback/form_responses.csv`.\n\n")
    elif not form:
        out.write("The responses file is empty.\n\n")
    else:
        headers = list(form[0].keys())
        consent_col = next((h for h in headers if h and "agree" in h.lower()), None)
        if consent_col is None:
            sys.exit("form_responses.csv: no consent column found (a question containing 'agree').")
        dropped = [h for h in headers if h and PERSONAL.search(h)]
        for h in dropped:
            warnings.append(f"dropped personal column: {h}")
        keep = [h for h in headers if h and h not in dropped and h != consent_col and h.lower() != "timestamp"]
        consented = [r for r in form if (r.get(consent_col) or "").strip().lower().startswith("yes")]
        out.write(f"| | |\n|---|---|\n| Responses | {len(form)} |\n| Gave consent (counted) | {len(consented)} |\n")
        dates = sorted((r.get("Timestamp") or "")[:10] for r in consented if r.get("Timestamp"))
        if dates:
            out.write(f"| First / latest | {dates[0]} / {dates[-1]} |\n")
        out.write("\n")
        choice_cols = [h for h in keep if not OPEN_QUESTION.search(h)]
        open_cols = [h for h in keep if OPEN_QUESTION.search(h)]
        for h in choice_cols:
            counts = Counter((r.get(h) or "").strip() for r in consented if (r.get(h) or "").strip())
            if not counts or len(counts) > 12:
                continue
            out.write(f"**{md(h)}**\n\n| Answer | People |\n|---|---|\n")
            for answer, n in counts.most_common():
                out.write(f"| {md(answer)} | {n} |\n")
            out.write("\n")
        if open_cols:
            out.write("### Written answers\n\n| Code | Question | Answer |\n|---|---|---|\n")
            for i, r in enumerate(consented, start=1):
                for h in open_cols:
                    if (r.get(h) or "").strip():
                        out.write(f"| F{i:02d} | {md(h)} | {md(r[h])} |\n")
            out.write("\n")

    # ---- direct messages ----
    msgs = rows_of(FEEDBACK / "messages.csv")
    out.write("## Messages sent directly\n\n")
    if not msgs:
        out.write("None recorded yet. Add them to `lahori/feedback/messages.csv`, only with the sender's permission.\n")
    else:
        ok = [m for m in msgs if (m.get("permission") or "").strip().lower() == "yes"]
        skipped = len(msgs) - len(ok)
        if skipped:
            warnings.append(f"{skipped} message(s) skipped: permission is not 'yes'")
        out.write("| Code | Date | Channel | Message |\n|---|---|---|---|\n")
        for m in ok:
            code = (m.get("code") or "").strip()
            if not re.fullmatch(r"M\d{2,3}", code):
                warnings.append(f"message code '{code}' should look like M01, not a name")
            out.write(f"| {md(code)} | {md(m.get('date'))} | {md(m.get('channel'))} | {md(m.get('message'))} |\n")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(out.getvalue(), encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}")
    for w in warnings:
        print("  warning:", w)


if __name__ == "__main__":
    main()
