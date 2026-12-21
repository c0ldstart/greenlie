"""Executed in a separate Python process, not inside the CLI."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path


class Collector:
    def __init__(self):
        self.tests = {}
        self.collection_errors = []

    def pytest_collection_finish(self, session):
        for item in session.items:
            self.tests.setdefault(item.nodeid, {})

    def pytest_collectreport(self, report):
        if report.failed:
            self.collection_errors.append(report.nodeid)

    def pytest_runtest_logreport(self, report):
        state = report.outcome
        if hasattr(report, "wasxfail"):
            state = "xfail" if state == "skipped" else "xpass" if state == "passed" else state
        phases = self.tests.setdefault(report.nodeid, {})
        phases.setdefault(report.when, []).append(state)

    def result(self):
        results = {}
        for node, phases in self.tests.items():
            states = [state for values in phases.values() for state in values]
            setup = phases.get("setup", [])
            complete = (len(setup) == 1 and len(phases.get("teardown", [])) == 1
                        and (setup != ["passed"] or len(phases.get("call", [])) == 1))
            if "failed" in states:
                outcome = "failed"
            elif not complete:
                outcome = "incomplete"
            elif "xpass" in states:
                outcome = "xpass"
            elif "xfail" in states:
                outcome = "xfail"
            elif "skipped" in states:
                outcome = "skipped"
            elif all(phases.get(p) == ["passed"] for p in ("setup", "call", "teardown")):
                outcome = "passed"
            else:
                outcome = "incomplete"
            results[node] = {"outcome": outcome, "phases": phases}
        return results


def main():
    import pytest

    # Match python -m pytest's project import path after loading the runner.
    sys.path.insert(0, os.getcwd())
    output, *args = sys.argv[1:]
    plugin = Collector()
    code = int(pytest.main(args, plugins=[plugin]))
    data = {"pytest_exit": code, "tests": plugin.result(),
            "collection_errors": plugin.collection_errors}
    Path(output).write_text(json.dumps(data, sort_keys=True), encoding="utf-8")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
