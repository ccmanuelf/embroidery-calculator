"""Pre-push private-data scan.

Looks for private words and figures in everything a push publishes: the files git tracks or has staged, the commit
messages and the branch name, and optionally the pull-request text. The word list is private and is not in this
repository; give its path in EMBROIDERY_PRIVATE_WORDS. Run from the repository's top:

    EMBROIDERY_PRIVATE_WORDS=/path/outside/the/repo/words.txt backend/.venv/bin/python scripts/prepush_scan.py \
        [--base origin/main] [--pr-text <file>]

The list holds one entry per line; blank lines and lines starting with # are skipped. An entry is matched without
regard to case, and an entry that starts with a digit or a symbol must not touch another digit on either side, nor
follow a digit and a decimal point, so "12.5" does not match inside "112.55" and "8712" not inside "7.8712". A comma
always ends a field, so after one it matches, also right after a digit, as in a CSV row ("3,8712") or "x,8712". The
cost is false alarms: an entry whose first group is three digits ("712", "712.5", "712,500") also matches after a
thousands comma ("21,712", "21,712.5", "21,712,500"), and any entry matches after a decimal comma ("8712" in "3,8712"
written for 3.8712). Each stops a push that may be clean; the scan finds everything it found before this rule. A line
starting with "re:" is a Python regular expression.

It prints each hit as file:line and the list's line number, never the word itself, so its output can be read
anywhere. Exit code 0 when clean, 1 on a hit, 2 when the list is missing.
"""

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout


def patterns(path: Path) -> list[tuple[int, re.Pattern]]:
    found = []
    for number, line in enumerate(path.read_text().splitlines(), 1):
        entry = line.strip()
        if not entry or entry.startswith("#"):
            continue
        if entry.startswith("re:"):
            found.append((number, re.compile(entry[3:], re.IGNORECASE)))
        elif entry[0].isalnum() and not entry[0].isdigit():
            found.append((number, re.compile(re.escape(entry), re.IGNORECASE)))
        else:
            found.append((number, re.compile(r"(?<!\d)(?<!\d\.)" + re.escape(entry) + r"(?!\d)", re.IGNORECASE)))
    return found


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="origin/main")
    parser.add_argument("--pr-text")
    args = parser.parse_args()
    where = os.environ.get("EMBROIDERY_PRIVATE_WORDS")
    if not where or not Path(where).is_file():
        print("Set EMBROIDERY_PRIVATE_WORDS to the private word list (kept outside this repository).")
        return 2
    words = patterns(Path(where))
    if not words:
        print("The private word list is empty.")
        return 2

    texts: list[tuple[str, str]] = []
    files = set(git("ls-files", "-z").split("\0")) | set(git("diff", "--cached", "--name-only", "-z").split("\0"))
    for name in sorted(f for f in files if f):
        path = ROOT / name
        if path.is_file():
            try:
                texts.append((name, path.read_text()))
            except UnicodeDecodeError:
                texts.append((name, path.read_bytes().decode("latin-1")))
        texts.append(("path " + name, name))
    texts.append(("branch name", git("branch", "--show-current")))
    texts.append(("commit messages", git("log", "--format=%B", f"{args.base}..HEAD")))
    if args.pr_text:
        texts.append(("pull-request text", Path(args.pr_text).read_text()))

    hits = 0
    for label, text in texts:
        for line_number, line in enumerate(text.splitlines(), 1):
            for list_line, pattern in words:
                if pattern.search(line):
                    hits += 1
                    print(f"{label}:{line_number}: matches list line {list_line}")
    print(f"{hits} hit(s) in {len(texts)} texts against {len(words)} list entries.")
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main())
