#!/usr/bin/env python3
"""readme-table -- write the README review table from tools/*/meta.yaml, so it is never typed by hand.

The hand-kept table had lost 33 of 123 entries and showed an old date, pin or status on others
(measured 2026-12-24, FamilyPAI W420).

  readme-table.py            rewrite the table in the worktree README.md
  readme-table.py --staged   compare the staged README.md with the staged entries (the pre-commit form)
Exit 0 = written or equal, 1 = the staged table differs, 2 = the table markers are missing.
"""

import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
BEGIN = "<!-- BEGIN review table: written by scripts/readme-table.py -->\n"
END = "<!-- END review table -->\n"
HEAD = (
    "| Tool | Last verified | Pin (`upstream_head`) | Phase | Status |\n"
    "|------|--------------|----------------------|-------|--------|\n"
)
ICONS = {"active": "✅", "watch": "👀", "experimental": "🧪", "deprecated": "🗄️"}


def row(tool_id, data):
    name = str(data.get("display_name") or tool_id).replace("|", "/")
    pin = str(data["upstream_head"])[:12] if data.get("upstream_head") else "-"
    phase = (data.get("relevance_to_personalai") or {}).get("phase", "-")
    status = data.get("status")
    label = f"{ICONS.get(status, '')} {status}".strip()
    link = f"[{name}](tools/{tool_id}/meta.yaml)"
    return (
        f"| {link} | {data.get('last_verified', '-')} | `{pin}` | {phase} | {label} |\n"
    )


def table(root):
    rows = [
        row(p.parent.name, yaml.safe_load(p.read_text(encoding="utf-8")) or {})
        for p in root.glob("tools/*/meta.yaml")
    ]
    return HEAD + "".join(sorted(rows, key=str.casefold))


def rebuilt(root):
    """(README text now, README text with a fresh table); None when a marker is missing."""
    text = (root / "README.md").read_text(encoding="utf-8")
    if text.count(BEGIN) != 1 or text.count(END) != 1:
        return None
    before, rest = text.split(BEGIN)
    after = rest.split(END)[1]
    return text, before + BEGIN + table(root) + END + after


def staged_tree(root, into):
    cmd = ["git", "-C", str(root), "checkout-index", "--all", f"--prefix={into}/"]
    subprocess.run(cmd, check=True)
    return Path(into)


def main(argv):
    root = Path(argv[argv.index("--root") + 1]) if "--root" in argv else ROOT
    with tempfile.TemporaryDirectory() as tmp:
        staged = "--staged" in argv
        pair = rebuilt(staged_tree(root.resolve(), tmp) if staged else root)
    if pair is None:
        print("[readme-table] README.md lost its table markers", file=sys.stderr)
        return 2
    now, fresh = pair
    if not staged:
        (root / "README.md").write_text(fresh, encoding="utf-8")
        return 0
    if now != fresh:
        print(
            "[readme-table] README.md table differs from the entries; run "
            "python3 scripts/readme-table.py and commit README.md with them",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
