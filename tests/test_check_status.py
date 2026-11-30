import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "check-status.py"


def run(root, *args):
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--root", str(root), *args],
        capture_output=True,
        text=True,
        check=False,
    )


def entry(root, tid, body):
    d = root / "tools" / tid
    d.mkdir(parents=True)
    (d / "meta.yaml").write_text(f"tool_id: {tid}\n{body}", encoding="utf-8")


def test_active_without_runs_on_is_refused(tmp_path):
    entry(tmp_path, "pytest-timeout", "status: active\nlast_verified: 2026-11-27\n")
    r = run(tmp_path)
    assert r.returncode == 1 and "pytest-timeout" in r.stderr


def test_active_with_empty_runs_on_is_refused(tmp_path):
    entry(tmp_path, "x", "status: active\nruns_on: []\n")
    assert run(tmp_path).returncode == 1


def test_active_with_runs_on_passes(tmp_path):
    entry(tmp_path, "crawl4ai", 'status: active\nruns_on:\n  - "lxc131: docker"\n')
    assert run(tmp_path).returncode == 0


def test_watch_with_runs_on_passes(tmp_path):
    entry(tmp_path, "caveman", 'status: watch\nruns_on:\n  - "cc-host: skill"\n')
    assert run(tmp_path).returncode == 0


def test_status_comment_is_not_part_of_the_value(tmp_path):
    entry(tmp_path, "gstack", "status: watch  # demoted from active\n")
    assert run(tmp_path).returncode == 0


def test_unparseable_file_is_exit_2(tmp_path):
    entry(tmp_path, "bad", "status: [active\n")
    assert run(tmp_path).returncode == 2


def test_staged_reads_the_index_not_the_worktree(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    entry(tmp_path, "t", "status: active\n")
    subprocess.run(["git", "-C", str(tmp_path), "add", "tools/t/meta.yaml"], check=True)
    (tmp_path / "tools/t/meta.yaml").write_text(
        'tool_id: t\nstatus: active\nruns_on:\n  - "h: x"\n', encoding="utf-8"
    )
    assert run(tmp_path, "--staged").returncode == 1
    assert run(tmp_path).returncode == 0


def test_live_register_is_clean():
    assert run(SCRIPT.parent.parent).returncode == 0
