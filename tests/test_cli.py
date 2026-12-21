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
    report = json.loads((tmp_path / "report.json").read_text())
    assert report["verified"] is False
    assert run(tmp_path, "diff").returncode == 1
    assert run(tmp_path, "snapshot").returncode == 2


def test_no_tests_refuses_snapshot(tmp_path):
    result = run(tmp_path, "snapshot", "--", "-q")
    assert result.returncode == 1
    assert not (tmp_path / ".greenlie/baseline.json").exists()


def test_healthy_check(tmp_path):
    (tmp_path / "test_example.py").write_text("def test_a(): pass\n")
    assert run(tmp_path, "snapshot", "--", "-q").returncode == 0
    assert run(tmp_path, "check").returncode == 0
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
