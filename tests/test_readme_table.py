import importlib.util
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "readme-table.py"
_spec = importlib.util.spec_from_file_location("readme_table", SCRIPT)
rt = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rt)


def run(root, *args):
    cmd = [sys.executable, str(SCRIPT), "--root", str(root), *args]
    return subprocess.run(cmd, capture_output=True, text=True, check=False)


def git(root, *args):
    subprocess.run(["git", "-C", str(root), *args], check=True)


def register(root, status):
    (root / "tools/t").mkdir(parents=True, exist_ok=True)
    (root / "tools/t/meta.yaml").write_text(
        f"tool_id: t\nstatus: {status}\n", encoding="utf-8"
    )


def test_staged_table_must_follow_the_staged_entry(tmp_path):
    git(tmp_path, "init", "-q")
    register(tmp_path, "watch")
    (tmp_path / "README.md").write_text(
        f"top\n{rt.BEGIN}{rt.END}end\n", encoding="utf-8"
    )
    git(tmp_path, "add", ".")
    assert run(tmp_path, "--staged").returncode == 1
    assert run(tmp_path).returncode == 0
    assert run(tmp_path, "--staged").returncode == 1  # written, not yet staged
    git(tmp_path, "add", ".")
    assert run(tmp_path, "--staged").returncode == 0
    register(tmp_path, "deprecated")
    git(tmp_path, "add", "tools/t/meta.yaml")
    assert run(tmp_path, "--staged").returncode == 1
    text = (tmp_path / "README.md").read_text(encoding="utf-8")
    assert text.startswith("top\n") and text.endswith("end\n") and "watch |" in text


def test_a_readme_without_markers_is_exit_2(tmp_path):
    register(tmp_path, "watch")
    (tmp_path / "README.md").write_text("x\n", encoding="utf-8")
    assert run(tmp_path).returncode == 2


def test_live_table_lists_every_entry():
    now, fresh = rt.rebuilt(ROOT)
    assert now == fresh
    assert (
        rt.table(ROOT).count("/meta.yaml) | ")
        == len(list(ROOT.glob("tools/*/meta.yaml")))
        > 100
    )
