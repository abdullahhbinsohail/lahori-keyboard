#!/usr/bin/env python3
"""
Check the keyboard on a laptop, without building the app.

    python lahori/tools/check.py                 run all regression cases + privacy checks
    python lahori/tools/check.py try kia achaa   show what the keyboard suggests for some words
    python lahori/tools/check.py --release       also fail if the dictionary is the sample

Needs a JDK (javac + java). Android Studio's bundled one is found automatically, or set JAVA_HOME.
Compiles the real engine (app/src/main/java/org/lahorikeyboard/nlp/LahoriEngine.java), so what
passes here is what runs on the phone. Run build_dictionary.py first after changing the table or
fixes.csv.
"""

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LAHORI = ROOT / "lahori"
ENGINE = ROOT / "app" / "src" / "main" / "java" / "org" / "lahorikeyboard" / "nlp" / "LahoriEngine.java"
PROVIDER = ROOT / "app" / "src" / "main" / "kotlin" / "dev" / "patrickgold" / "florisboard" / "ime" / "nlp" / "latin" / "LatinLanguageProvider.kt"
MANIFEST = ROOT / "app" / "src" / "main" / "AndroidManifest.xml"
CHECKER = LAHORI / "tools" / "LahoriCheck.java"
DICT = ROOT / "app" / "src" / "main" / "assets" / "ime" / "dict" / "lahori.tsv"
CASES = LAHORI / "data" / "regression_cases.csv"
BUILD = LAHORI / "build" / "classes"

# Anything that could log, store or send text. The engine and provider must contain none of these.
FORBIDDEN = [
    (r"\bflogDebug\b|\bflogInfo\b|\bflogWarning\b", "debug logging"),
    (r"\bLog\.[dievw]\(|android\.util\.Log", "Android logging"),
    (r"\bprintln\b|System\.out|System\.err", "printing"),
    (r"FileOutputStream|FileWriter|openFileOutput|\.writeText\(|\.appendText\(", "writing files"),
    (r"SharedPreferences|DataStore", "saving preferences"),
    (r"\bSocket\b|HttpURLConnection|\bURL\(|OkHttp|Retrofit", "network access"),
]


def find_tool(name):
    exe = name + (".exe" if os.name == "nt" else "")
    candidates = []
    if os.environ.get("JAVA_HOME"):
        candidates.append(Path(os.environ["JAVA_HOME"]) / "bin" / exe)
    which = shutil.which(name)
    if which:
        candidates.append(Path(which))
    candidates += [
        Path(r"C:\Program Files\Android\Android Studio\jbr\bin") / exe,
        Path("/Applications/Android Studio.app/Contents/jbr/Contents/Home/bin") / exe,
        Path("/opt/android-studio/jbr/bin") / exe,
        Path.home() / "android-studio" / "jbr" / "bin" / exe,
    ]
    for c in candidates:
        if c.exists():
            return str(c)
    sys.exit(f"Could not find {name}. Install Android Studio or a JDK, or set JAVA_HOME.")


def compile_engine():
    BUILD.mkdir(parents=True, exist_ok=True)
    cmd = [find_tool("javac"), "-encoding", "UTF-8", "--release", "8", "-Xlint:-options",
           "-d", str(BUILD), str(ENGINE), str(CHECKER)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stdout + r.stderr)
        sys.exit("Engine did not compile.")


def run_checker(*args):
    cmd = [find_tool("java"), "-Dfile.encoding=UTF-8", "-cp", str(BUILD), "LahoriCheck", *args]
    return subprocess.run(cmd).returncode


def privacy_checks():
    problems = []
    manifest = MANIFEST.read_text(encoding="utf-8")
    if "android.permission.INTERNET" in manifest:
        problems.append("AndroidManifest.xml asks for INTERNET permission")
    for path in (ENGINE, PROVIDER):
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            code = line.split("//")[0]
            if code.strip().startswith("*") or code.strip().startswith("/*"):
                continue
            for pattern, what in FORBIDDEN:
                if re.search(pattern, code):
                    problems.append(f"{path.name}:{n} {what}: {line.strip()}")
            if "flogError" in code and re.search(r"\b(word|content|candidate|composition)\b", code):
                problems.append(f"{path.name}:{n} error log mentions user input: {line.strip()}")
    print("\nPrivacy checks")
    print("  app manifest has no INTERNET permission:", "yes" if "INTERNET" not in manifest else "NO")
    print("  engine/provider never log, save or send input:", "yes" if not problems else "NO")
    for p in problems:
        print("   -", p)
    return not problems


def dictionary_meta():
    meta = {}
    for line in DICT.read_text(encoding="utf-8").splitlines():
        if line.startswith("#meta\t"):
            _, k, v = line.split("\t", 2)
            meta[k] = v
        elif line.startswith("W\t"):
            break
    return meta


def main():
    args = sys.argv[1:]
    release = "--release" in args
    args = [a for a in args if a != "--release"]
    if not DICT.exists():
        sys.exit(f"{DICT.relative_to(ROOT)} is missing. Run: python lahori/tools/build_dictionary.py")
    compile_engine()
    if args and args[0] == "try":
        if len(args) < 2:
            sys.exit("usage: check.py try word [word ...]")
        sys.exit(run_checker("try", str(DICT), *args[1:]))

    meta = dictionary_meta()
    print(f"Dictionary: {meta.get('words', '?')} spellings from {meta.get('source', '?')} "
          f"(built {meta.get('built', '?')}, {meta.get('fixes_applied', '0')} fixes)")
    ok = run_checker("cases", str(DICT), str(CASES)) == 0
    ok = privacy_checks() and ok
    if meta.get("sample") == "1":
        print("\nWARNING: dictionary is built from the SAMPLE table, not the real frequency table.")
        if release:
            ok = False
    print("\nALL CHECKS PASSED" if ok else "\nCHECKS FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
