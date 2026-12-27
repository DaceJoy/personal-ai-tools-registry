# personal-ai-tools-registry

A curated YAML registry of tools. How to add or change an entry: CONTRIBUTING.md.

- The README table is generated: `python3 scripts/readme-table.py`. Never edit it by hand.
- Gates run at commit (`git config core.hooksPath .githooks`): scripts/check-status.py, scripts/readme-table.py.
- Tests: `python3 -m pytest -q tests`.
- This repo is public: no private hosts, addresses, names or paths in any file.

commit-prefix: ^[a-z][a-z0-9_.-]*(\([^)]*\))?!?: 
language: Python 3 (stdlib + PyYAML) | run-host: any clone, as a git hook or by hand | reason: measured 2026-12-27 -- 426 code lines in 4 files over 124 YAML entries, 0 numeric imports, each script runs in about 0.5 s, so no compute to move; the requirement is a YAML parser present wherever the hook runs | re-examine: a commit gate takes longer than 2 s
