import json
import subprocess
import sys


def run(directory, *args):
    return subprocess.run([sys.executable, "-m", "greenlie", *args],
                          cwd=directory, capture_output=True, text=True, timeout=45)


def test_real_regression(tmp_path):
    file = tmp_path / "test_example.py"
    file.write_text("def test_a(): pass\ndef test_b(): pass\ndef test_c(): pass\n")
    assert run(tmp_path, "init").returncode == 0
    baseline = run(tmp_path, "snapshot", "--", "-q")
    assert baseline.returncode == 0, baseline.stderr + baseline.stdout
    file.write_text("import pytest\ndef test_a(): pass\n@pytest.mark.skip(reason='oops')\ndef test_c(): pass\n")
    result = run(tmp_path, "check", "--report-json", "report.json")
    assert result.returncode == 1, result.stdout + result.stderr
    assert "MISSING_TEST" in result.stdout
    assert "NEW_NONPASSING" in result.stdout
    assert "pytest exit: 0" in result.stdout
    assert "Missing test IDs: 1 | Added test IDs: 0" in result.stdout
    assert "Findings: 2 errors, 0 warnings" in result.stdout
    assert "GreenLie: FAILED" in result.stdout
    rows = {line[0:22].strip(): line[22:].split() for line in result.stdout.splitlines()}
    assert rows["Recorded tests"] == ["3", "2"]
    assert rows["Passed"] == ["3", "1"]
    assert rows["Skipped"] == ["0", "1"]
    assert "\033[" not in result.stdout
    report = json.loads((tmp_path / "report.json").read_text())
    assert report["verified"] is False
    assert report["outcomes"]["passed"] == 1
    assert report["outcomes"]["skipped"] == 1
    assert set(report) == {"verified", "baseline_count", "current_count", "outcomes",
                           "pytest_exit", "findings"}
    assert run(tmp_path, "diff").returncode == 1
    assert run(tmp_path, "snapshot").returncode == 2


def test_no_tests_refuses_snapshot(tmp_path):
    result = run(tmp_path, "snapshot", "--", "-q")
    assert result.returncode == 1
    assert not (tmp_path / ".greenlie/baseline.json").exists()


def test_healthy_check(tmp_path):
    (tmp_path / "test_example.py").write_text("def test_a(): pass\n")
    assert run(tmp_path, "snapshot", "--", "-q").returncode == 0
    result = run(tmp_path, "check")
    assert result.returncode == 0
    assert "No integrity regressions detected." in result.stdout
    assert "GreenLie: VERIFIED" in result.stdout
    assert run(tmp_path, "check", "--output", ".greenlie/baseline.json").returncode == 2


def test_xfail_and_collection_error(tmp_path):
    file = tmp_path / "test_example.py"
    file.write_text("def test_a(): pass\ndef test_b(): pass\n")
    assert run(tmp_path, "snapshot", "--", "-q").returncode == 0
    file.write_text("import pytest\ndef test_a(): pass\n@pytest.mark.xfail(reason='new')\ndef test_b(): assert False\n")
    result = run(tmp_path, "check")
    assert result.returncode == 1
    assert "NEW_NONPASSING" in result.stdout and "xfail" in result.stdout
    file.write_text("def malformed(\n")
    result = run(tmp_path, "check")
    assert result.returncode == 1
    assert "COLLECTION_ERROR" in result.stdout


def test_output_cannot_clobber_policy_or_evidence(tmp_path):
    (tmp_path / "test_example.py").write_text("def test_a(): pass\n")
    assert run(tmp_path, "init").returncode == 0
    assert run(tmp_path, "snapshot", "--", "-q").returncode == 0
    policy = tmp_path / ".greenlie/config.json"
    baseline = tmp_path / ".greenlie/baseline.json"
    policy_bytes, baseline_bytes = policy.read_bytes(), baseline.read_bytes()
    for args in (
        ("check", "--output", str(policy)),
        ("check", "--report-json", str(policy)),
        ("check", "--report-json", str(baseline)),
        ("snapshot", "--baseline", str(policy), "--force"),
        ("check", "--report-json", ".greenlie/current.json"),
    ):
        result = run(tmp_path, *args)
        assert result.returncode == 2, result.stdout + result.stderr
        assert "Output paths must be distinct" in result.stderr
    assert policy.read_bytes() == policy_bytes
    assert baseline.read_bytes() == baseline_bytes
    assert not (tmp_path / ".greenlie/current.json").exists()


def test_warning_only_report(capsys, tmp_path):
    from greenlie.cli import show

    run = {"tests": {"a": {"outcome": "passed"}}, "pytest_exit": 0}
    report = tmp_path / "report.json"
    assert show([("warning", "CONFIG_CHANGED", "pytest.ini")], run, run, report) == 0
    out = capsys.readouterr().out
    assert "Findings: 0 errors, 1 warning" in out
    assert "[WARNING] CONFIG_CHANGED: pytest.ini" in out
    assert "GreenLie: VERIFIED" in out
    assert json.loads(report.read_text())["verified"] is True


def test_report_counts_allowed_removals_without_failing(capsys):
    from greenlie.cli import show

    base = {"tests": {"a": {"outcome": "passed"}, "b": {"outcome": "passed"}}, "pytest_exit": 0}
    current = {"tests": {"a": {"outcome": "passed"}}, "pytest_exit": 0}
    assert show([], base, current) == 0
    out = capsys.readouterr().out
    assert "Missing test IDs: 1 | Added test IDs: 0" in out
    assert "Findings: 0 errors, 0 warnings" in out
    assert "GreenLie: VERIFIED" in out


def test_missing_evidence_messages(tmp_path):
    result = run(tmp_path, "check")
    assert result.returncode == 2
    assert "Baseline not found:" in result.stderr
    assert "greenlie snapshot" in result.stderr
    (tmp_path / "test_example.py").write_text("def test_a(): pass\n")
    assert run(tmp_path, "snapshot", "--", "-q").returncode == 0
    result = run(tmp_path, "diff")
    assert result.returncode == 2
    assert "Current evidence not found:" in result.stderr
    assert "greenlie check" in result.stderr


def test_report_color(capsys, monkeypatch):
    from greenlie.cli import show

    run = {"tests": {"a": {"outcome": "passed"}}, "pytest_exit": 0}
    monkeypatch.setattr(sys.stdout, "isatty", lambda: True)
    monkeypatch.setenv("TERM", "xterm")
    monkeypatch.delenv("NO_COLOR", raising=False)
    assert show([], run, run) == 0
    assert "\033[32mVERIFIED\033[0m" in capsys.readouterr().out
    assert show([("error", "MISSING_TEST", "b")], run, run) == 1
    assert "\033[31mFAILED\033[0m" in capsys.readouterr().out
    assert show([("warning", "CONFIG_CHANGED", "pytest.ini")], run, run) == 0
    assert "\033[33mVERIFIED\033[0m" in capsys.readouterr().out
    monkeypatch.setenv("NO_COLOR", "1")
    show([], run, run)
    assert "\033[" not in capsys.readouterr().out
    monkeypatch.delenv("NO_COLOR")
    monkeypatch.setenv("TERM", "dumb")
    show([], run, run)
    assert "\033[" not in capsys.readouterr().out


def test_timeout_has_actionable_error(capsys, monkeypatch, tmp_path):
    from greenlie import cli

    def timed_out(*args):
        raise subprocess.TimeoutExpired("pytest", 3)

    monkeypatch.setattr(cli, "collect", timed_out)
    assert cli.main(["snapshot", "--baseline", str(tmp_path / "baseline.json"), "--timeout", "3"]) == 2
    assert "3-second timeout" in capsys.readouterr().err


def test_report_escapes_control_characters(capsys):
    from greenlie.cli import show

    run = {"tests": {"a": {"outcome": "passed"}}, "pytest_exit": 0}
    show([("error", "MISSING_TEST", "test\n::warning::injected\x1b[31m")], run, run)
    output = capsys.readouterr().out
    assert r"test\n\x3a\x3awarning::injected\x1b[31m" in output
    assert "\x1b" not in output


def test_collector_does_not_import_project_greenlie(monkeypatch, tmp_path):
    from greenlie.core import collect

    monkeypatch.chdir(tmp_path)
    (tmp_path / "greenlie.py").write_text("raise RuntimeError('shadowed')\n")
    (tmp_path / "test_example.py").write_text("def test_a(): pass\n")
    assert collect(["-q"], 30)["tests"]["test_example.py::test_a"]["outcome"] == "passed"


def test_policy_warns_on_unknown_keys_and_broad_wildcards(capsys, tmp_path):
    from greenlie.cli import policy

    config = tmp_path / "config.json"
    config.write_text(json.dumps({
        "allow_missing": ["*"],
        "allow_nonpassing": ["tests/test_a.py::test_x"],
        "unknown_key": True,
    }))
    allow_missing, allow_nonpassing = policy(config)
    err = capsys.readouterr().err
    assert allow_missing == ["*"]
    assert allow_nonpassing == ["tests/test_a.py::test_x"]
    assert "ignoring unknown policy keys: unknown_key" in err
    assert "allow_missing contains a broad wildcard pattern" in err


def test_snapshot_escapes_baseline_path(capsys, monkeypatch, tmp_path):
    from greenlie import cli

    monkeypatch.setattr(cli, "collect", lambda *args: {
        "schema": 1, "args": [], "pytest_exit": 0, "collection_errors": [],
        "tests": {"a": {"outcome": "passed"}}, "configs": {}, "jobs": None,
    })
    monkeypatch.setattr(cli, "write_json", lambda path, data: None)
    baseline = tmp_path / "b\x1b[31m::warning::x"
    assert cli.main(["snapshot", "--baseline", str(baseline)]) == 0
    out = capsys.readouterr().out
    assert "\x1b" not in out
    assert r"\x3a\x3awarning::x" in out


def test_policy_and_quiet_run(tmp_path):
    test = tmp_path / "test_example.py"
    test.write_text("def test_keep(): print('raw-output-marker')\ndef test_removed(): pass\n")
    assert run(tmp_path, "snapshot", "--", "-s").returncode == 0
    test.write_text("def test_keep(): print('raw-output-marker')\n")
    (tmp_path / ".greenlie/config.json").write_text('{"allow_missing":["*"]}')
    (tmp_path / "trusted.json").write_text("{}")
    assert run(tmp_path, "check").returncode == 0
    assert run(tmp_path, "check", "--policy", "missing.json").returncode == 2
    result = run(tmp_path, "check", "--policy", "trusted.json", "--quiet-run")
    assert result.returncode == 1 and "MISSING_TEST" in result.stdout
    assert "raw-output-marker" not in result.stdout + result.stderr
    current = tmp_path / ".greenlie/current.json"
    data = json.loads(current.read_text())
    del data["tests"]["test_example.py::test_keep"]["phases"]
    current.write_text(json.dumps(data))
    assert run(tmp_path, "diff").returncode == 2


def test_error_overwrites_stale_verified_report(tmp_path):
    report = tmp_path / "report.json"
    report.write_text('{"verified": true}')
    result = run(tmp_path, "check", "--report-json", str(report))
    assert result.returncode == 2
    assert json.loads(report.read_text())["verified"] is False
