import os
import subprocess
import textwrap
from pathlib import Path

import pytest


@pytest.mark.parametrize(("event", "files", "exit_code", "expected"), [
    ("push", ["README.md"], 0, "true"),
    ("pull_request", ["README.md"], 0, "false"),
    ("pull_request", ["README.md", "src/greenlie/core.py"], 0, "true"),
    ("pull_request", ["assets/test_example.py"], 0, "true"),
    ("pull_request", ["docs/test_example.py"], 0, "true"),
    ("pull_request", [], 1, "true"),
])
def test_ci_change_detection(tmp_path, monkeypatch, event, files, exit_code, expected):
    workflow = (Path(__file__).resolve().parents[1] / ".github/workflows/tests.yml").read_text()
    script = workflow.split("      - name: Check changed files", 1)[1]
    script = textwrap.dedent(script.split("        run: |\n", 1)[1].split("\n  tests:", 1)[0])
    output = tmp_path / "output"
    monkeypatch.setenv("EVENT_NAME", event)
    monkeypatch.setenv("BASE_SHA", "abc")
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))
    result = subprocess.CompletedProcess([], exit_code, b"\0".join(f.encode() for f in files) + b"\0", b"")
    monkeypatch.setattr(subprocess, "run", lambda *args, **kwargs: result)
    exec(compile(script, "workflow", "exec"), {})
    assert output.read_text().strip() == f"run_tests={expected}"
