from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

from . import __version__
from .core import collect, compare, counts, integrity, read_json, validate, write_json

DEFAULT = ".greenlie/baseline.json"
CONFIG = ".greenlie/config.json"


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
        if name == "snapshot":
            command.add_argument("--force", action="store_true", help="Explicitly replace baseline")
        else:
            command.add_argument("--output", default=".greenlie/current.json")
            command.add_argument("--report-json", help="Write machine-readable findings")
    command = commands.add_parser("diff", aliases=["report"], help="Compare existing evidence without executing tests")
    command.add_argument("--baseline", default=DEFAULT)
    command.add_argument("--current", default=".greenlie/current.json")
    command.add_argument("--report-json")
    return root


def policy():
    if not Path(CONFIG).exists():
        return [], []
    config = read_json(CONFIG)
    if not isinstance(config, dict):
        raise ValueError("Policy must be an object")
    result = []
    for name in ("allow_missing", "allow_nonpassing"):
        patterns = config.get(name, [])
        if not isinstance(patterns, list) or any(not isinstance(p, str) or not p for p in patterns):
            raise ValueError(f"{name} must be a list of nonempty strings")
        result.append(patterns)
    return result


def show(findings, base, current, path=None):
    failed = any(level == "error" for level, _, _ in findings)
    color = sys.stdout.isatty() and "NO_COLOR" not in os.environ
    status = "FAILED" if failed else "VERIFIED"
    print("\nGREENLIE | CI integrity report")
    print(f"Baseline: {len(base['tests'])} tests | Current: {len(current['tests'])} tests")
    print("Outcomes: " + ", ".join(f"{k}={v}" for k, v in counts(current).items() if v))
    for level, rule, detail in findings:
        print(f"[{level.upper()}] {rule}: {detail}")
    print(f"pytest exit: {current['pytest_exit']}")
    print("GreenLie: " + (f"\033[{31 if failed else 32}m{status}\033[0m" if color else status))
    if path:
        write_json(path, {"verified": not failed, "baseline_count": len(base["tests"]),
                         "current_count": len(current["tests"]), "outcomes": counts(current),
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
        protected = [CONFIG, getattr(opts, "jobs_json", None)]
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
        if opts.command == "snapshot":
            if Path(opts.baseline).exists() and not opts.force:
                raise ValueError("Baseline already exists; use --force only after reviewing changes")
            run = collect(pytest_args or [], opts.timeout, opts.jobs_json)
            findings = integrity(run)
            if findings:
                return show(findings, run, run)
            write_json(opts.baseline, run)
            print(f"Saved trusted baseline: {opts.baseline} ({len(run['tests'])} tests)")
            return 0
        base = validate(read_json(opts.baseline))
        allow_missing, allow_nonpassing = policy()
        if opts.command == "check":
            current = collect(base["args"] if pytest_args is None else pytest_args,
                              opts.timeout, opts.jobs_json)
            write_json(opts.output, current)
        else:
            current = validate(read_json(opts.current))
        return show(compare(base, current, allow_missing, allow_nonpassing),
                    base, current, opts.report_json)
    except (OSError, ValueError, TypeError, KeyError, subprocess.TimeoutExpired) as error:
        print(f"greenlie: {error}", file=sys.stderr)
        return 2
