#!/usr/bin/env python3
"""check-status -- refuse a `status: active` entry that names no `runs_on:` host.

`active` means "a dependency or a service we run" (FamilyPAI docs/INTAKE-RUBRIC.md, ADOPT row), and
`runs_on:` is where the household runs it -- the field the release alarm keys on. An active entry
without it is a claim nothing checks: measured 2026-11-30 (FamilyPAI W403), 7 of 10 active entries
lacked it, 5 of them ran nowhere, and one was written that way four days after the rule was decided.
One-directional on purpose: `watch` + runs_on is legal (a HARVESTED skill we run, e.g. caveman).

--staged also refuses (W420) a runs_on item without a probe that the daily reader (FamilyPAI
registry-fact-probe.py) can run. The reader's alarm is one flag for the whole register and was already
up on 11 of 25 days, so an unprobed item could join it unseen. The reader's own validator judges the probe where a household checkout is present;
elsewhere the check is that kind, host and name are set.

  check-status.py              every tools/*/meta.yaml in the worktree
  check-status.py --staged     only staged meta.yaml files, read from the index (the pre-commit form)
Exit 0 = clean, 1 = a violation (listed), 2 = a file that does not parse.
"""

import functools
import importlib.util
import os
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


@functools.cache
def probe_reader():
    """The daily reader's probe validator, or None on a machine without a household checkout."""
    hooks = os.environ.get("PAI_GIT_HOOKS_DIR")
    active = Path.home() / "code/active"
    homes = [Path(hooks).parent] if hooks else []
    for d in [*homes, active / "FamilyPAI/scripts", active / "familypai-core/scripts"]:
        path = d / "registry-fact-probe.py"
        if not path.is_file():
            continue
        spec = importlib.util.spec_from_file_location("registry_fact_probe", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod._validate_probe
    return None


def probe_violations(data):
    runs = data.get("runs_on")
    if runs is None:
        return []
    if not isinstance(runs, list):
        return ["runs_on: is not a list"]
    out = []
    for n, item in enumerate(runs, 1):
        probe = item.get("probe") if isinstance(item, dict) else None
        if not isinstance(probe, dict) or not all(
            probe.get(k) for k in ("kind", "host", "name")
        ):
            out.append(f"runs_on item {n} has no probe: {{kind, host, name}}")
            continue
        reader = probe_reader()
        why = reader(probe) if reader else None
        if why:
            out.append(f"runs_on item {n}: {why}")
    return out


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
    staged = "--staged" in argv
    for name, text in sources(staged, root):
        seen += 1
        try:
            why = violations(text)
        except yaml.YAMLError as e:
            broken.append(f"{name}: does not parse ({e.__class__.__name__})")
            continue
        if why:
            bad.append(f"{name}: {why}")
        if staged:
            data = yaml.safe_load(text) or {}
            bad += [f"{name}: {w}" for w in probe_violations(data)]
    for line in broken + bad:
        print(f"[check-status] {line}", file=sys.stderr)
    if broken:
        return 2
    if bad:
        print(
            "[check-status] form of runs_on: and probe: is in CONTRIBUTING.md; "
            "an entry we do not run is status: watch without runs_on",
            file=sys.stderr,
        )
        return 1
    print(f"[check-status] {seen} entries, 0 active without runs_on")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
