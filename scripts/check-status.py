#!/usr/bin/env python3
"""check-status -- refuse a `status: active` entry that names no `runs_on:` host.

`active` means "a dependency or a service we run" (FamilyPAI docs/INTAKE-RUBRIC.md, ADOPT row), and
`runs_on:` is where the household runs it -- the field the release alarm keys on. An active entry
without it is a claim nothing checks: measured 2026-11-30 (FamilyPAI W403), 7 of 10 active entries
lacked it, 5 of them ran nowhere, and one was written that way four days after the rule was decided.
One-directional on purpose: `watch` + runs_on is legal (a HARVESTED skill we run, e.g. caveman).

  check-status.py              every tools/*/meta.yaml in the worktree
  check-status.py --staged     only staged meta.yaml files, read from the index (the pre-commit form)
Exit 0 = clean, 1 = a violation (listed), 2 = a file that does not parse.
"""

import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


def violations(text):
    data = yaml.safe_load(text) or {}
    if data.get("status") != "active":
        return None
    runs = data.get("runs_on")
    if isinstance(runs, list) and any(str(r).strip() for r in runs):
        return None
    return "status: active without a runs_on: host (INTAKE-RUBRIC ADOPT = a service we run)"


def sources(staged, root):
    if not staged:
        for p in sorted(root.glob("tools/*/meta.yaml")):
            yield str(p.relative_to(root)), p.read_text(encoding="utf-8")
        return
    names = subprocess.run(
        [
            "git",
            "-C",
            str(root),
            "diff",
            "--cached",
            "--name-only",
            "--diff-filter=ACMR",
            "--",
            "tools/*/meta.yaml",
        ],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split()
    for n in names:
        blob = subprocess.run(
            ["git", "-C", str(root), "show", f":{n}"],
            capture_output=True,
            text=True,
            check=True,
        )
        yield n, blob.stdout


def main(argv):
    root = Path(argv[argv.index("--root") + 1]) if "--root" in argv else ROOT
    bad, broken, seen = [], [], 0
    for name, text in sources("--staged" in argv, root):
        seen += 1
        try:
            why = violations(text)
        except yaml.YAMLError as e:
            broken.append(f"{name}: does not parse ({e.__class__.__name__})")
            continue
        if why:
            bad.append(f"{name}: {why}")
    for line in broken + bad:
        print(f"[check-status] {line}", file=sys.stderr)
    if broken:
        return 2
    if bad:
        print(
            "[check-status] add runs_on: (see CONTRIBUTING.md) or set status: watch",
            file=sys.stderr,
        )
        return 1
    print(f"[check-status] {seen} entries, 0 active without runs_on")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
