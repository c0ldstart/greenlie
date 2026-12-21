from __future__ import annotations

import fnmatch
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from .collector import classify_phases

SCHEMA = 1
OUTCOMES = {"passed", "skipped", "xfail", "xpass", "failed", "incomplete"}
CONFIGS = (
    "pytest.ini", ".pytest.ini", "pytest.toml", ".pytest.toml",
    "pyproject.toml", "setup.cfg", "tox.ini", "conftest.py", "action.yml",
    ".greenlie/config.json",
)
SKIP_DIRS = {".git", ".venv", "venv", ".tox", ".nox", "__pycache__", "build", "dist", "node_modules", ".pytest_cache"}


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     delete=False) as f:
        tmp = Path(f.name)
        json.dump(data, f, indent=2, sort_keys=True)
        f.write("\n")
    try:
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def load_jobs(path):
    """Read a full GitHub Jobs API response, or a flat array of jobs."""
    if not path:
        return None
    data = read_json(path)
    if isinstance(data, dict):
        jobs = data.get("jobs")
        if not isinstance(jobs, list) or data.get("total_count", len(jobs)) != len(jobs):
            raise ValueError("Incomplete jobs response; provide every page as a flat array.")
    else:
        jobs = data
    if not isinstance(jobs, list) or not jobs:
        raise ValueError("Job export must be a nonempty array.")
    result = {}
    for job in jobs:
        if not isinstance(job, dict) or not isinstance(job.get("name"), str) or not job["name"]:
            raise ValueError("Each job needs a nonempty name.")
        name = job["name"]
        if name in result:
            raise ValueError(f"Duplicate job name: {name}; export one uniquely named job per matrix entry.")
        conclusion = job.get("conclusion")
        result[name] = conclusion if isinstance(conclusion, str) else "incomplete"
    return result


def config_hashes():
    paths = {Path(p) for p in CONFIGS if Path(p).is_file()}
    for pattern in (
        ".github/workflows/*.yml", ".github/workflows/*.yaml",
        ".github/actions/*/action.yml", ".github/actions/*/action.yaml",
    ):
        paths.update(p for p in Path(".").glob(pattern) if p.is_file())
    for root, dirs, files in os.walk("."):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.endswith(".egg-info")]
        if "conftest.py" in files:
            candidate = Path(root) / "conftest.py"
            if candidate.is_file():
                paths.add(candidate)
    return {p.as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(paths)}


def collect(args, timeout, jobs_path=None, quiet=False):
    # The in-process plugin captures node identifiers and all test phases.
    with tempfile.TemporaryDirectory(prefix="greenlie-") as directory:
        path = Path(directory) / "run.json"
        # Use the installed collector even when the project contains a greenlie package.
        command = [sys.executable, str(Path(__file__).with_name("collector.py")), str(path), *args]
        output = subprocess.DEVNULL if quiet else None
        completed = subprocess.run(command, timeout=timeout, stdout=output, stderr=output)
        if not path.is_file():
            raise ValueError(f"pytest did not produce evidence (exit {completed.returncode}). Is pytest installed?")
        data = read_json(path)
        if data.get("pytest_exit") != completed.returncode:
            raise ValueError("Runner exit status disagrees with recorded evidence.")
    data.update(schema=SCHEMA, args=list(args), configs=config_hashes(), jobs=load_jobs(jobs_path))
    validate(data)
    return data


def validate(data):
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        raise ValueError("Unsupported or missing evidence schema.")
    if not isinstance(data.get("args"), list) or not all(isinstance(a, str) for a in data["args"]):
        raise ValueError("Invalid test arguments.")
    if type(data.get("pytest_exit")) is not int:
        raise ValueError("Invalid pytest exit status.")
    if not isinstance(data.get("collection_errors"), list) or not all(isinstance(e, str) for e in data["collection_errors"]):
        raise ValueError("Missing collection errors.")
    tests = data.get("tests")
    if not isinstance(tests, dict):
        raise ValueError("Invalid test evidence.")
    for node, entry in tests.items():
        if not isinstance(node, str) or not isinstance(entry, dict) or entry.get("outcome") not in OUTCOMES:
            raise ValueError("Invalid test evidence.")
        if "phases" in entry:
            phases = entry["phases"]
            if not isinstance(phases, dict) or any(
                not isinstance(p, str) or not isinstance(states, list)
                or not all(isinstance(s, str) for s in states)
                for p, states in phases.items()
            ):
                raise ValueError("Invalid test phase evidence.")
            if classify_phases(phases) != entry["outcome"]:
                raise ValueError(f"Test outcome disagrees with recorded phases: {node}")
    configs = data.get("configs")
    if not isinstance(configs, dict) or any(
        not isinstance(k, str) or not isinstance(v, str) for k, v in configs.items()
    ):
        raise ValueError("Invalid config evidence.")
    if "jobs" not in data:
        raise ValueError("Missing jobs evidence field.")
    jobs = data["jobs"]
    if jobs is not None and (not isinstance(jobs, dict) or not jobs or
                             any(not isinstance(k, str) or not isinstance(v, str) for k, v in jobs.items())):
        raise ValueError("Invalid jobs evidence.")
    return data


def integrity(data):
    findings = []
    if data["pytest_exit"] != 0:
        findings.append(("error", "PYTEST_EXIT", f"pytest exited {data['pytest_exit']}"))
    if not data["tests"]:
        findings.append(("error", "EMPTY_SUITE", "No tests recorded"))
    if data["collection_errors"]:
        findings.append(("error", "COLLECTION_ERROR", ", ".join(data["collection_errors"])))
    for node, test in sorted(data["tests"].items()):
        if test["outcome"] in {"failed", "incomplete", "xpass"}:
            findings.append(("error", "UNHEALTHY_TEST", f"{node}: {test['outcome']}"))
    if not any(t["outcome"] == "passed" for t in data["tests"].values()):
        findings.append(("error", "NO_PASSES", "No fully passing tests recorded"))
    if data["jobs"] is not None:
        for name, conclusion in sorted(data["jobs"].items()):
            if conclusion not in {"success", "skipped", "neutral"}:
                findings.append(("error", "UNHEALTHY_JOB", f"{name}: {conclusion}"))
    return findings


def compare(base, current, allow_missing=(), allow_nonpassing=()):
    validate(base)
    validate(current)
    findings = integrity(current)
    if integrity(base):
        findings.append(("error", "INVALID_BASELINE", "Baseline is not a healthy completed run"))
    if base["args"] != current["args"]:
        findings.append(("error", "ARGS_CHANGED", "pytest arguments differ from baseline"))
    def allowed(node, patterns):
        return any(fnmatch.fnmatchcase(node, p.replace("[", "[[]")) for p in patterns)
    before, after = base["tests"], current["tests"]
    for node in sorted(before.keys() - after.keys()):
        if not allowed(node, allow_missing):
            findings.append(("error", "MISSING_TEST", node))
    for node, test in sorted(after.items()):
        if test["outcome"] in {"skipped", "xfail"} and before.get(node, {}).get("outcome") != test["outcome"]:
            if not allowed(node, allow_nonpassing):
                findings.append(("error", "NEW_NONPASSING", f"{node}: {test['outcome']}"))
    if base["jobs"] is not None:
        if current["jobs"] is None:
            findings.append(("error", "MISSING_JOB_EVIDENCE", "Baseline includes jobs but current evidence does not"))
        else:
            for job, old in sorted(base["jobs"].items()):
                new = current["jobs"].get(job)
                if new is None:
                    findings.append(("error", "MISSING_JOB", job))
                elif old == "success" and new != "success":
                    findings.append(("error", "JOB_REGRESSION", f"{job}: success -> {new}"))
            for job in sorted(current["jobs"].keys() - base["jobs"].keys()):
                if current["jobs"][job] != "success":
                    findings.append(("error", "NEW_NONPASSING_JOB", f"{job}: {current['jobs'][job]}"))
    for file in sorted(base["configs"].keys() | current["configs"].keys()):
        if base["configs"].get(file) != current["configs"].get(file):
            findings.append(("warning", "CONFIG_CHANGED", file))
    return findings


def counts(run):
    result = {outcome: 0 for outcome in sorted(OUTCOMES)}
    for test in run["tests"].values():
        result[test["outcome"]] += 1
    return result
