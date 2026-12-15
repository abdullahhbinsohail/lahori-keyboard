#!/usr/bin/env python3
"""
Build the keyboard's dictionary from the frequency table.

    python lahori/tools/build_dictionary.py            # uses lahori/data/frequency_table.csv
    python lahori/tools/build_dictionary.py --release  # same, but refuses the sample table

Reads
  lahori/data/frequency_table.csv   the frequency table (see lahori/data/SOURCES.md)
  lahori/data/fixes.csv             fixes from the test rounds, applied in order
Writes
  app/src/main/assets/ime/dict/lahori.tsv   the file the keyboard loads

Table columns (header names are matched loosely, Excel CSV is fine):
  spelling     how people wrote it            (also: word, variant, token)
  count        how often it appeared           (also: frequency, freq, n, occurrences)
  language     roman_urdu / english / punjabi  (also: ur, en, pa; two as english;roman_urdu)
  word_group   one name for all spellings of a word, e.g. kya for kya/kia/kiya (optional)
  offensive    yes to hide it when the offensive-word filter is on (optional)
Lines starting with # are ignored. A spelling used in two languages (main, to, or) can appear
twice; the counts are added and both languages kept.

Fix actions in fixes.csv (one row per fix, see lahori/testing/HOW_TO_FIX.md):
  add             word, count, language[, target = word_group]   add a missing spelling
  set_count       word, count                                    re-rank a spelling
  block           word                                           never suggest it
  no_autocorrect  word = what they typed, target = suggestion or *   never mark that fix bold

Standard library only, Python 3.8+.
"""

import argparse
import csv
import datetime
import hashlib
import io
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LAHORI = ROOT / "lahori"
DEFAULT_TABLE = LAHORI / "data" / "frequency_table.csv"
SAMPLE_TABLE = LAHORI / "data" / "sample_frequency_table.csv"
DEFAULT_FIXES = LAHORI / "data" / "fixes.csv"
DEFAULT_OUT = ROOT / "app" / "src" / "main" / "assets" / "ime" / "dict" / "lahori.tsv"

HEADER_ALIASES = {
    "spelling": ["spelling", "word", "variant", "token", "spellings"],
    "count": ["count", "frequency", "freq", "n", "occurrences", "times"],
    "language": ["language", "lang", "languages"],
    "word_group": ["word_group", "group", "standard", "standard_form", "meaning", "base", "headword"],
    "offensive": ["offensive", "flag", "flags"],
}
LANG_ALIASES = {
    "ur": ["roman_urdu", "roman urdu", "urdu", "ur", "ru", "roman-urdu"],
    "en": ["english", "en", "eng"],
    "pa": ["punjabi", "pa", "pnb", "pb", "panjabi", "roman_punjabi", "roman punjabi"],
}
FIX_ACTIONS = {"add", "set_count", "block", "no_autocorrect"}


def read_text(path):
    raw = path.read_bytes()
    for enc in ("utf-8-sig", "cp1252"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    sys.exit(f"Cannot read {path}: save it as UTF-8 CSV.")


def csv_rows(path):
    lines = [l for l in read_text(path).splitlines() if l.strip() and not l.lstrip().startswith("#")]
    return list(csv.DictReader(io.StringIO("\n".join(lines))))


def match_headers(fieldnames, path):
    found = {}
    lowered = {(f or "").strip().lower().replace(" ", "_"): f for f in fieldnames or []}
    for key, aliases in HEADER_ALIASES.items():
        for a in aliases:
            if a in lowered:
                found[key] = lowered[a]
                break
    missing = [k for k in ("spelling", "count") if k not in found]
    if missing:
        sys.exit(f"{path.name}: needs columns {missing}. Found: {fieldnames}")
    return found


def norm_lang(value, warnings, where):
    """One language name -> code. Several can be given as "english;roman_urdu" (see norm_langs)."""
    v = (value or "").strip().lower()
    if not v:
        return ""
    for code, aliases in LANG_ALIASES.items():
        if v in aliases:
            return code
    warnings.append(f"{where}: unknown language '{value}' kept as is")
    return v.replace(",", "_")


def norm_langs(value, warnings, where):
    return [c for c in (norm_lang(p, warnings, where) for p in re.split(r"[;|/]", value or "")) if c]


def is_yes(value):
    return (value or "").strip().lower() in ("yes", "y", "1", "true", "o", "offensive")


def load_table(path, min_count, warnings):
    rows = csv_rows(path)
    if not rows:
        sys.exit(f"{path.name} has no rows.")
    h = match_headers(list(rows[0].keys()), path)
    words = {}  # key -> dict(display_counts, count, langs, group, offensive)
    skipped = 0
    for i, r in enumerate(rows, start=2):
        where = f"{path.name} row {i}"
        spelling = (r.get(h["spelling"]) or "").strip()
        if not spelling:
            skipped += 1
            continue
        if any(c.isspace() for c in spelling):
            warnings.append(f"{where}: '{spelling}' has a space; the keyboard suggests single words, skipped")
            skipped += 1
            continue
        try:
            count = int(float((r.get(h["count"]) or "0").strip()))
        except ValueError:
            warnings.append(f"{where}: count '{r.get(h['count'])}' is not a number, skipped")
            skipped += 1
            continue
        langs = norm_langs(r.get(h["language"]) if "language" in h else "", warnings, where)
        group = (r.get(h["word_group"]) or "").strip().lower() if "word_group" in h else ""
        offensive = is_yes(r.get(h["offensive"])) if "offensive" in h else False
        key = spelling.lower()
        w = words.setdefault(key, {"displays": {}, "count": 0, "langs": set(), "groups": {}, "offensive": False})
        w["displays"][spelling] = w["displays"].get(spelling, 0) + count
        w["count"] += count
        w["langs"].update(langs)
        if group:
            w["groups"][group] = w["groups"].get(group, 0) + count
        w["offensive"] = w["offensive"] or offensive
    dropped = [k for k, w in words.items() if w["count"] < min_count]
    for k in dropped:
        del words[k]
    return words, skipped, len(dropped)


def apply_fixes(words, path, warnings):
    if not path.exists():
        return [], []
    rows = csv_rows(path)
    no_auto = []
    applied = []
    for i, r in enumerate(rows, start=2):
        r = {k.strip().lower(): (v or "").strip() for k, v in r.items() if k}
        where = f"{path.name} row {i} ({r.get('fix_id', '?')})"
        action = r.get("action", "").lower()
        word = r.get("word", "")
        key = word.lower()
        if action not in FIX_ACTIONS:
            sys.exit(f"{where}: unknown action '{action}'. Use one of {sorted(FIX_ACTIONS)}")
        if not word:
            sys.exit(f"{where}: 'word' is empty")
        if action == "add":
            try:
                count = int(r.get("count") or "1")
            except ValueError:
                sys.exit(f"{where}: count must be a number")
            langs = norm_langs(r.get("language"), warnings, where)
            w = words.setdefault(key, {"displays": {}, "count": 0, "langs": set(), "groups": {}, "offensive": False})
            w["displays"][word] = w["displays"].get(word, 0) + max(count, 1)
            w["count"] = max(w["count"], count)
            w["langs"].update(langs)
            if r.get("target"):
                w["groups"][r["target"].lower()] = 10 ** 12  # fix wins over the table's group
        elif action == "set_count":
            if key not in words:
                sys.exit(f"{where}: '{word}' is not in the dictionary (use add)")
            try:
                words[key]["count"] = int(r.get("count") or "")
            except ValueError:
                sys.exit(f"{where}: count must be a number")
        elif action == "block":
            if key in words:
                del words[key]
            else:
                warnings.append(f"{where}: '{word}' was not in the dictionary; nothing to block")
        elif action == "no_autocorrect":
            target = (r.get("target") or "*").lower()
            no_auto.append((key, target))
        applied.append(r.get("fix_id", f"row{i}"))
    return no_auto, applied


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--table", type=Path, default=DEFAULT_TABLE)
    ap.add_argument("--fixes", type=Path, default=DEFAULT_FIXES)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--min-count", type=int, default=1, help="drop spellings seen fewer times (default 1)")
    ap.add_argument("--autocorrect", choices=["on", "off"], default="on",
                    help="off = never mark any fix bold")
    ap.add_argument("--min-autocorrect-count", type=int, default=5,
                    help="a fix is only marked bold if the table saw it at least this often (default 5)")
    ap.add_argument("--release", action="store_true", help="refuse to build from the sample table")
    args = ap.parse_args()

    table = args.table
    sample = False
    if not table.exists():
        if args.release:
            sys.exit(f"--release: {table} not found. Add the frequency table first.")
        print(f"NOTE: {table.relative_to(ROOT) if table.is_relative_to(ROOT) else table} not found, "
              f"using the SAMPLE table (made-up counts).")
        table = SAMPLE_TABLE
    if table.resolve() == SAMPLE_TABLE.resolve() or "SAMPLE - NOT STUDY DATA" in read_text(table)[:300]:
        sample = True
        if args.release:
            sys.exit("--release: refusing to build a release from the SAMPLE table.")

    warnings = []
    words, skipped, dropped = load_table(table, args.min_count, warnings)
    no_auto, applied = apply_fixes(words, args.fixes, warnings)

    def pick(d):
        return max(sorted(d), key=lambda k: d[k]) if d else ""

    entries = []
    for key, w in words.items():
        display = pick(w["displays"]) or key
        entries.append((display, w["count"], ",".join(sorted(w["langs"])), pick(w["groups"]) or key,
                        "o" if w["offensive"] else ""))
    entries.sort(key=lambda e: (-e[1], e[0].lower()))

    lang_counts = {}
    multi = []
    for e in entries:
        for l in (e[2].split(",") if e[2] else ["?"]):
            lang_counts[l] = lang_counts.get(l, 0) + 1
        if "," in e[2]:
            multi.append(e[0])

    sha = hashlib.sha256(table.read_bytes()).hexdigest()[:16]
    out = io.StringIO()
    out.write("#lahori-dict\t1\n")
    meta = {
        "built": datetime.date.today().isoformat(),
        "source": table.name,
        "source_sha256": sha,
        "sample": "1" if sample else "0",
        "autocorrect": args.autocorrect,
        "min_autocorrect_count": str(args.min_autocorrect_count),
        "words": str(len(entries)),
        "fixes_applied": str(len(applied)),
    }
    for k, v in meta.items():
        out.write(f"#meta\t{k}\t{v}\n")
    out.write("# W word count langs group flags | N typed suggestion (never auto-commit)\n")
    for display, count, langs, group, flags in entries:
        out.write(f"W\t{display}\t{count}\t{langs}\t{group}\t{flags}".rstrip("\t") + "\n")
    for frm, to in no_auto:
        out.write(f"N\t{frm}\t{to}\n")

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(out.getvalue(), encoding="utf-8", newline="\n")

    names = {"ur": "Roman Urdu", "en": "English", "pa": "Punjabi"}
    print(f"Built {args.out.relative_to(ROOT) if args.out.is_relative_to(ROOT) else args.out}")
    print(f"  source: {table.name} (sha256 {sha}){'  <-- SAMPLE, not real data' if sample else ''}")
    print(f"  spellings: {len(entries)}  |  " + ", ".join(
        f"{names.get(k, k)} {v}" for k, v in sorted(lang_counts.items())))
    print(f"  in more than one language: {len(multi)} ({', '.join(multi[:8])}{'...' if len(multi) > 8 else ''})")
    print(f"  rows skipped: {skipped}  |  below --min-count: {dropped}  |  fixes applied: {len(applied)}")
    if warnings:
        print(f"  {len(warnings)} warning(s):")
        for w in warnings[:30]:
            print("   -", w)
        if len(warnings) > 30:
            print(f"   ... and {len(warnings) - 30} more")


if __name__ == "__main__":
    main()
