from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

from . import __version__
from .core import collect, compare, counts, integrity, read_json, validate, write_json

DEFAULT = ".greenlie/baseline.json"
CONFIG = ".greenlie/config.json"


def printable(value):
    # Test IDs and job names can contain terminal or workflow command controls.
    text = "".join(c if c.isprintable() else ascii(c)[1:-1] for c in str(value))
    return re.sub(r"::(?=[\w-]+(?: |::))", r"\\x3a\\x3a", text).replace("##[", r"\x23#[")


def parser():
    root = argparse.ArgumentParser(prog="greenlie", description="Trust execution, not checkmarks.")
    root.add_argument("--version", action="version", version=__version__)
    commands = root.add_subparsers(dest="command", required=True)
    commands.add_parser("init", help="Create a starter policy")
    for name in ("snapshot", "check"):
        command = commands.add_parser(name, help="Record a baseline" if name == "snapshot" else "Run and verify tests")
        command.add_argument("--baseline", default=DEFAULT)
        command.add_argument("--timeout", type=int, default=600)
        command.add_argument("--jobs-json", help="Optional completed GitHub jobs export")
        command.add_argument("--quiet-run", action="store_true", help="Suppress raw pytest output")
        if name == "snapshot":
            command.add_argument("--force", action="store_true", help="Explicitly replace baseline")
        else:
            command.add_argument("--policy", help="Path to trusted policy JSON")
            command.add_argument("--output", default=".greenlie/current.json")
            command.add_argument("--report-json", help="Write machine-readable findings")
    command = commands.add_parser("diff", aliases=["report"], help="Compare existing evidence without executing tests")
    command.add_argument("--baseline", default=DEFAULT)
    command.add_argument("--current", default=".greenlie/current.json")
    command.add_argument("--report-json")
    command.add_argument("--policy", help="Path to trusted policy JSON")
    return root


def policy(path=CONFIG):
    if not Path(path).exists():
        return [], []
    config = read_json(path)
    if not isinstance(config, dict):
        raise ValueError("Policy must be an object")
    allowed_keys = ("allow_missing", "allow_nonpassing")
    unknown = sorted(set(config) - set(allowed_keys))
    if unknown:
        print(f"greenlie: warning: ignoring unknown policy keys: {printable(', '.join(unknown))}", file=sys.stderr)
    result = []
    for name in allowed_keys:
        patterns = config.get(name, [])
        if not isinstance(patterns, list) or any(not isinstance(p, str) or not p for p in patterns):
            raise ValueError(f"{name} must be a list of nonempty strings")
        if any(set(p) <= {"*", "?"} for p in patterns):
            print(f"greenlie: warning: {name} contains a broad wildcard pattern", file=sys.stderr)
        result.append(patterns)
    return result


def show(findings, base, current, path=None):
    errors = sum(level == "error" for level, _, _ in findings)
    warnings = sum(level == "warning" for level, _, _ in findings)
    failed = errors > 0
    color = sys.stdout.isatty() and "NO_COLOR" not in os.environ and os.environ.get("TERM") != "dumb"
    status = "FAILED" if failed else "VERIFIED"
    before, after = counts(base), counts(current)
    missing = len(base["tests"].keys() - current["tests"].keys())
    added = len(current["tests"].keys() - base["tests"].keys())

    print(f"\nGREENLIE v{__version__} | CI integrity report")
    print("-" * 42)
    print(f"{'Test results':<22}{'Baseline':>10}{'Current':>10}")
    print(f"{'Recorded tests':<22}{len(base['tests']):>10}{len(current['tests']):>10}")
    for key, label in (
        ("passed", "Passed"), ("skipped", "Skipped"), ("xfail", "Expected failures"),
        ("xpass", "Unexpected passes"), ("failed", "Failed"), ("incomplete", "Incomplete"),
    ):
        print(f"{label:<22}{before[key]:>10}{after[key]:>10}")
    print("-" * 42)
    print(f"Missing test IDs: {missing} | Added test IDs: {added}")
    print(f"Findings: {errors} error{'s' if errors != 1 else ''}, "
          f"{warnings} warning{'s' if warnings != 1 else ''}")
    for level, rule, detail in findings:
        print(f"[{level.upper()}] {rule}: {printable(detail)}")
    if not findings:
        print("No integrity regressions detected.")
    print("-" * 42)
    print(f"pytest exit: {current['pytest_exit']} ({'SUCCESS' if current['pytest_exit'] == 0 else 'NONZERO'})")
    code = 31 if failed else 33 if warnings else 32
    print("GreenLie: " + (f"\033[{code}m{status}\033[0m" if color else status))
    if path:
        write_json(path, {"verified": not failed, "baseline_count": len(base["tests"]),
                         "current_count": len(current["tests"]), "outcomes": after,
                         "pytest_exit": current["pytest_exit"],
                         "findings": [{"severity": l, "rule": r, "detail": d} for l, r, d in findings]})
    return int(failed)


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    pytest_args = None
    if "--" in args:
        index = args.index("--")
        pytest_args, args = args[index + 1:], args[:index]
    opts = parser().parse_args(args)
    report_path = None
    try:
        if pytest_args is not None and opts.command not in {"snapshot", "check"}:
            raise ValueError("Only snapshot and check accept pytest arguments after --")
        if opts.command == "init":
            if Path(CONFIG).exists():
                raise ValueError(f"{CONFIG} already exists")
            write_json(CONFIG, {"allow_missing": [], "allow_nonpassing": []})
            print(f"Created {CONFIG}")
            return 0
        # Validate destinations before executing pytest or writing evidence.
        protected = [CONFIG, getattr(opts, "policy", None), getattr(opts, "jobs_json", None)]
        if opts.command == "snapshot":
            outputs = [opts.baseline]
        else:
            protected.append(opts.baseline)
            if opts.command == "check":
                outputs = [opts.output, opts.report_json]
            else:
                protected.append(opts.current)
                outputs = [opts.report_json]
        paths = [Path(p).resolve() for p in outputs if p]
        if len(paths) != len(set(paths)) or set(paths) & {Path(p).resolve() for p in protected if p}:
            raise ValueError("Output paths must be distinct from each other and from input evidence or policy")
        if getattr(opts, "report_json", None):
            report_path = opts.report_json
            write_json(report_path, {"verified": False, "error": "Verification did not complete"})
        if opts.command == "snapshot":
            if Path(opts.baseline).exists() and not opts.force:
                raise ValueError("Baseline already exists; use --force only after reviewing changes")
            run = collect(pytest_args or [], opts.timeout, opts.jobs_json, opts.quiet_run)
            findings = integrity(run)
            if findings:
                return show(findings, run, run)
            write_json(opts.baseline, run)
            print(f"Saved trusted baseline: {printable(opts.baseline)} ({len(run['tests'])} tests)")
            return 0
        if not Path(opts.baseline).is_file():
            raise ValueError(f"Baseline not found: {opts.baseline}. "
                             "Create a reviewed baseline with greenlie snapshot or use --baseline.")
        base = validate(read_json(opts.baseline))
        if opts.policy is not None and not Path(opts.policy).is_file():
            raise ValueError(f"Policy not found: {opts.policy}")
        allow_missing, allow_nonpassing = policy(opts.policy or CONFIG)
        if opts.command == "check":
            current = collect(base["args"] if pytest_args is None else pytest_args,
                              opts.timeout, opts.jobs_json, opts.quiet_run, opts.policy)
            write_json(opts.output, current)
        else:
            if not Path(opts.current).is_file():
                raise ValueError(f"Current evidence not found: {opts.current}. "
                                 "Run greenlie check first or use --current.")
            current = validate(read_json(opts.current))
        return show(compare(base, current, allow_missing, allow_nonpassing),
                    base, current, opts.report_json)
    except subprocess.TimeoutExpired as error:
        if report_path:
            try:
                write_json(report_path, {"verified": False, "error": "pytest timed out"})
            except OSError:
                pass
        print(f"greenlie: pytest exceeded the {error.timeout}-second timeout. "
              "Review the run or increase --timeout.", file=sys.stderr)
        return 2
    except (OSError, ValueError, TypeError, KeyError) as error:
        if report_path:
            try:
                write_json(report_path, {"verified": False, "error": "Verification failed"})
            except OSError:
                pass
        print(f"greenlie: {printable(error)}", file=sys.stderr)
        return 2
