import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "check-status.py"
_spec = importlib.util.spec_from_file_location("check_status", SCRIPT)
check_status = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check_status)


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


def staged(tmp_path, body):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    entry(tmp_path, "t", body)
    subprocess.run(["git", "-C", str(tmp_path), "add", "tools/t/meta.yaml"], check=True)
    return run(tmp_path, "--staged")


GOOD = "{kind: pip, host: cc-host, name: simplemma, version: '2.0.0'}"


@pytest.mark.parametrize("status", ["active", "watch"])
def test_staged_item_without_a_probe_is_refused(tmp_path, status):
    r = staged(tmp_path, f'status: {status}\nruns_on:\n  - "cc-host: pip x"\n')
    assert r.returncode == 1 and "probe" in r.stderr


def test_staged_second_item_without_a_probe_is_refused(tmp_path):
    body = f"status: active\nruns_on:\n  - at: a\n    probe: {GOOD}\n  - at: b\n"
    r = staged(tmp_path, body)
    assert r.returncode == 1 and "item 2" in r.stderr


def test_staged_typed_probe_passes(tmp_path):
    body = f"status: active\nruns_on:\n  - at: a\n    probe: {GOOD}\n"
    assert staged(tmp_path, body).returncode == 0


def test_staged_runs_on_that_is_not_a_list_is_refused(tmp_path):
    assert staged(tmp_path, 'status: watch\nruns_on: "cc-host"\n').returncode == 1


@pytest.mark.parametrize(
    "probe",
    [
        "{kind: cmd, host: cc-host, name: x}",
        "{kind: pip, host: nowhere, name: x}",
        "{kind: pip, host: cc-host, name: '-x'}",
    ],
)
def test_staged_probe_the_daily_reader_would_refuse_is_refused(tmp_path, probe):
    if check_status.probe_reader() is None:
        pytest.skip("no household checkout with registry-fact-probe.py on this machine")
    body = f"status: active\nruns_on:\n  - at: a\n    probe: {probe}\n"
    assert staged(tmp_path, body).returncode == 1


def test_without_the_daily_reader_the_presence_check_still_holds(monkeypatch):
    monkeypatch.setattr(check_status, "probe_reader", lambda: None)
    assert check_status.probe_violations({"runs_on": ["cc-host: x"]})
    assert check_status.probe_violations({"runs_on": [{"probe": {"kind": "pip"}}]})
    ok = {"kind": "pip", "host": "h", "name": "x"}
    assert not check_status.probe_violations({"runs_on": [{"probe": ok}]})


def test_every_live_probe_passes_the_write_time_check():
    metas = sorted(SCRIPT.parent.parent.glob("tools/*/meta.yaml"))
    data = [yaml.safe_load(p.read_text(encoding="utf-8")) or {} for p in metas]
    assert sum(len(d.get("runs_on") or []) for d in data) >= 12
    assert [w for d in data for w in check_status.probe_violations(d)] == []


def test_live_register_is_clean():
    assert run(SCRIPT.parent.parent).returncode == 0
