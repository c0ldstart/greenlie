from copy import deepcopy

import pytest

from greenlie.collector import Collector
from greenlie.core import compare, config_hashes, integrity, load_jobs, validate, write_json


def evidence(tests=None, jobs=None):
    return {"schema": 1, "args": [], "pytest_exit": 0, "collection_errors": [],
            "tests": {k: {"outcome": v, "phases": {} if v == "incomplete" else
                          {"setup": ["passed"], "call": [v], "teardown": ["passed"]}}
                      for k, v in (tests or {"test.py::test_a": "passed"}).items()},
            "configs": {}, "jobs": jobs}


def rules(findings):
    return {r for _, r, _ in findings}


def test_healthy():
    assert compare(evidence(), evidence()) == []


def test_same_count_replacement():
    assert "MISSING_TEST" in rules(compare(evidence(), evidence({"test.py::test_b": "passed"})))


def test_new_skip_and_xfail():
    base = evidence({"a": "passed", "b": "passed", "c": "passed"})
    current = evidence({"a": "passed", "b": "skipped", "c": "xfail"})
    assert sum(r == "NEW_NONPASSING" for _, r, _ in compare(base, current)) == 2


def test_existing_skip_allowed():
    run = evidence({"a": "passed", "b": "skipped"})
    assert compare(run, run) == []


def test_allowlists():
    base = evidence({"a": "passed", "b": "passed", "c": "passed"})
    current = evidence({"a": "passed", "c": "skipped"})
    assert compare(base, current, ["b"], ["c"]) == []


def test_pytest_exit_and_incomplete():
    current = evidence({"a": "incomplete"})
    current["pytest_exit"] = 1
    assert {"PYTEST_EXIT", "UNHEALTHY_TEST", "NO_PASSES"} <= rules(integrity(current))


def test_config_drift():
    base = evidence()
    current = deepcopy(base)
    current["configs"]["pytest.ini"] = "changed"
    assert compare(base, current) == [("warning", "CONFIG_CHANGED", "pytest.ini")]


def test_changed_args():
    current = evidence()
    current["args"] = ["-k", "one"]
    assert "ARGS_CHANGED" in rules(compare(evidence(), current))


def test_missing_matrix_job_and_skip():
    base = evidence(jobs={"python 3.11": "success", "python 3.12": "success"})
    current = evidence(jobs={"python 3.11": "skipped"})
    assert {"MISSING_JOB", "JOB_REGRESSION"} <= rules(compare(base, current))


def test_job_evidence_missing():
    assert "MISSING_JOB_EVIDENCE" in rules(compare(evidence(jobs={"a": "success"}), evidence()))


def test_jobs_truncated(tmp_path):
    path = tmp_path / "jobs.json"
    write_json(path, {"total_count": 2, "jobs": [{"name": "one", "conclusion": "success"}]})
    with pytest.raises(ValueError):
        load_jobs(path)


@pytest.mark.parametrize("data", [
    {"jobs": [{"name": "build", "conclusion": "success"}]},
    {"total_count": True, "jobs": [{"name": "build", "conclusion": "success"}]},
    [{"name": "build", "status": "in_progress", "conclusion": "success"}],
    [{"name": "build", "status": "completed", "conclusion": None}],
    [{"name": "build", "conclusion": []}],
])
def test_jobs_reject_incomplete_or_invalid_exports(tmp_path, data):
    path = tmp_path / "jobs.json"
    write_json(path, data)
    with pytest.raises(ValueError):
        load_jobs(path)


def test_jobs_accept_complete_exports(tmp_path):
    path = tmp_path / "jobs.json"
    write_json(path, {"total_count": 1, "jobs": [
        {"name": "build", "status": "completed", "conclusion": "success"}]})
    assert load_jobs(path) == {"build": "success"}


def test_bad_schema():
    with pytest.raises(ValueError):
        validate({"schema": 99})


def test_collector_requires_setup_call_teardown():
    collector = Collector()
    collector.tests = {"a": {"setup": ["passed"], "call": ["passed"]},
                       "b": {"setup": ["passed"], "call": ["passed"], "teardown": ["failed"]}}
    assert collector.result()["a"]["outcome"] == "incomplete"
    assert collector.result()["b"]["outcome"] == "failed"


def test_new_skipped_job():
    assert "NEW_NONPASSING_JOB" in rules(compare(
        evidence(jobs={"a": "success"}),
        evidence(jobs={"a": "success", "b": "skipped"})))


def test_literal_parameter_allowlist():
    base = evidence({"a": "passed", "test[b]": "passed", "testb": "passed"})
    current = evidence({"a": "passed"})
    assert compare(base, current, ["test[b]"]) == [("error", "MISSING_TEST", "testb")]
    assert not compare(base, current, ["test*"])


@pytest.mark.parametrize("field,value", [("pytest_exit", False), ("collection_errors", [5])])
def test_malformed_evidence(field, value):
    run = evidence()
    run[field] = value
    with pytest.raises(ValueError):
        validate(run)


def test_config_hashes_tracks_nested_and_new_configs(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    for rel in (
        "pytest.toml",
        "conftest.py",
        "tests/conftest.py",
        ".greenlie/config.json",
        ".github/actions/local/action.yml",
        ".venv/conftest.py",
    ):
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# test\n", encoding="utf-8")
    (tmp_path / ".github/workflows/fake.yml").mkdir(parents=True)
    hashes = config_hashes()
    assert set(hashes) == {
        ".github/actions/local/action.yml",
        ".greenlie/config.json",
        "conftest.py",
        "pytest.toml",
        "tests/conftest.py",
    }


@pytest.mark.parametrize("configs", [{"pytest.ini": 123}, {1: "abc"}])
def test_validate_rejects_invalid_config_map(configs):
    run = evidence()
    run["configs"] = configs
    with pytest.raises(ValueError, match="Invalid config evidence"):
        validate(run)


def test_validate_rejects_outcome_phase_mismatch():
    run = evidence()
    run["tests"]["test.py::test_a"]["phases"] = {
        "setup": ["passed"], "call": ["failed"], "teardown": ["passed"]
    }
    with pytest.raises(ValueError, match="disagrees with recorded phases"):
        validate(run)


def test_validate_rejects_malformed_phases():
    run = evidence()
    run["tests"]["test.py::test_a"]["phases"] = {"setup": "passed"}
    with pytest.raises(ValueError, match="Invalid test phase evidence"):
        validate(run)


@pytest.mark.parametrize("change", [
    {"call": ["unknown"]}, {"call": ["passed", "passed"]}, {"extra": ["passed"]},
    {"setup": ["skipped"]}, {"teardown": ["xpass"]}, {"call": []},
])
def test_invalid_phase_sequences(change):
    run = evidence()
    run["tests"]["test.py::test_a"]["phases"].update(change)
    with pytest.raises(ValueError):
        validate(run)


def test_missing_phases_rejected():
    run = evidence()
    del run["tests"]["test.py::test_a"]["phases"]
    with pytest.raises(ValueError, match="phase"):
        validate(run)


def test_inputs_frozen_before_pytest(tmp_path, monkeypatch):
    from greenlie.core import collect

    monkeypatch.chdir(tmp_path)
    write_json("jobs.json", [{"name": "build", "conclusion": "success"}])
    write_json("trusted.json", {})
    write_json(".greenlie/config.json", {"allow_missing": ["*"]})
    original = config_hashes("trusted.json")
    assert original != config_hashes()
    (tmp_path / "test_run.py").write_text(
        "from pathlib import Path\ndef test_changes():\n"
        "    Path('jobs.json').write_text('[]')\n"
        "    Path('pytest.ini').write_text('[pytest]')\n")
    run = collect(["-q"], 30, "jobs.json", policy_path="trusted.json")
    assert run["pytest_exit"] == 0
    assert run["configs"] == original and run["jobs"] == {"build": "success"}
