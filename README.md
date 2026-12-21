# GreenLie

**Your CI is green. But is it telling the truth?**

![Python](https://img.shields.io/badge/Python-3.10%2B-39FF14?style=plastic) ![License](https://img.shields.io/badge/License-MIT-39FF14?style=plastic) ![Pytest](https://img.shields.io/badge/Testing-pytest-39FF14?style=plastic) ![Telemetry](https://img.shields.io/badge/Telemetry-None-39FF14?style=plastic)

GreenLie is a Python CLI that catches silent test regressions. It checks whether the tests that ran successfully before are still running today.

No AI. No API keys. Just evidence.

## Why GreenLie?

Imagine your project has 150 tests. After a code change, 20 disappear and 5 are skipped. The remaining 125 pass, so CI can still show a green checkmark.

GreenLie compares individual tests against a trusted baseline and flags unexpected changes.

```text
$ greenlie check

GREENLIE v0.1.3 | CI integrity report
------------------------------------------
Test results            Baseline   Current
Recorded tests                 3         2
Passed                         3         1
Skipped                        0         1
Expected failures              0         0
Unexpected passes              0         0
Failed                         0         0
Incomplete                     0         0
------------------------------------------
Missing test IDs: 1 | Added test IDs: 0
Findings: 2 errors, 0 warnings
[ERROR] MISSING_TEST: tests/test_auth.py::test_expired_token
[ERROR] NEW_NONPASSING: tests/test_api.py::test_timeout: skipped
------------------------------------------
pytest exit: 0 (SUCCESS)
GreenLie: FAILED
```

*Example report from a demonstration test suite. Missing and added ID counts include intentional changes allowed by policy; findings determine the final status.*

## Features

- Detect missing, newly skipped and newly expected-failing tests.
- Flag incomplete runs and unexpected passes.
- Compare runs against a reviewed baseline.
- Warn when tracked test or workflow configuration changes.
- Audit missing or unsuccessful CI jobs using exported job data.
- Allow intentional removals or skips through an explicit policy.
- Export JSON reports for CI pipelines.
- Select a trusted policy with `--policy`.
- Suppress raw pytest output with `--quiet-run`.

## Installation

Requires Python 3.10 or later and pytest 7 through 9. Clone or download this repository and open a terminal in its root:

```bash
python -m pip install .
```

## Quick start

In the Python environment and project directory where you normally run pytest:

```bash
greenlie init
greenlie snapshot -- -q
greenlie check
```

1. Initialize the GreenLie configuration.
2. Record a baseline from a healthy, reviewed version of your project.
3. Check future changes against that baseline.

Commit the reviewed `.greenlie/baseline.json` and `.greenlie/config.json` files to version control. Don't automatically replace the baseline on an unreviewed pull request.

## Commands

| Command | Description |
| --- | --- |
| `greenlie init` | Create a configuration file. |
| `greenlie snapshot` | Run tests and save a healthy baseline. |
| `greenlie check` | Run tests and detect regressions. |
| `greenlie diff` | Compare saved test results. |
| `greenlie report` | Show saved integrity findings. |

Save a JSON report:

```bash
greenlie check --report-json .greenlie/report.json
```

Exit codes: **0** verified, **1** integrity regression or unhealthy run, **2** invalid input or operational failure.

## GitHub Actions

Use GreenLie alongside your existing tests to catch unexpected changes in execution.

This repository includes a [GitHub Actions example](examples/greenlie-ci.yml) and a [composite action](action.yml). Set up Python and install your project's test dependencies first. The action installs GreenLie and runs pytest using the baseline's saved arguments.

Use the action from a reviewed commit SHA and obtain the baseline and policy from a trusted base commit. See the example for the `baseline` and `report` inputs. The action writes `.greenlie/current.json` and the configured JSON report. A regression fails the step.

You can also compare exported, completed job data:

```bash
greenlie snapshot --jobs-json baseline-jobs.json -- -q
greenlie check --jobs-json current-jobs.json
```

Use complete job exports from comparable workflow runs with unique job names. No live GitHub API connection is required.

## Trusted policies and quiet mode

Select a policy file from a trusted location. Explicit policy paths must exist.

```bash
greenlie check --policy /path/to/trusted/config.json --quiet-run
```

Quiet mode suppresses raw pytest output. Findings and JSON evidence may still contain sensitive test IDs and arguments.

The GitHub Action also accepts `policy` and `quiet-run` inputs:

```yaml
- uses: c0ldstart/greenlie@<reviewed-commit-sha>
  with:
    baseline: .greenlie/baseline.json
    policy: .greenlie/config.json
    report: .greenlie/report.json
    quiet-run: 'true'
```

Replace the SHA placeholder with a reviewed commit containing these updates.

## Intentional changes

Sometimes a test needs to be removed or skipped. Add an explicit exception to `.greenlie/config.json`:

```json
{
  "allow_missing": ["tests/test_legacy.py::test_old_api"],
  "allow_nonpassing": ["tests/test_network.py::test_service"]
}
```

Exceptions do not hide failed or incomplete test executions. Prefer exact test IDs when adding exceptions.

## What GreenLie doesn't do

GreenLie currently supports serial pytest runs. It doesn't measure code coverage, verify assertion quality, or guarantee bug-free software. It executes project code, so use it only on trusted projects, and keep secrets out of test IDs and shared reports.

## Security and privacy

- Pytest, plugins, dependency installation and project code can access the runner environment and network. GreenLie does not sandbox them. Avoid privileged credentials and `pull_request_target` when running pull request code.
- GreenLie does not send telemetry or call the GitHub API. Package installation may contact a package index. Tests and plugins may make their own network requests.
- Evidence includes test IDs, pytest arguments, configuration hashes and optional job names and conclusions. Pytest output can contain captured logs and secrets. Review logs and artifacts before sharing them, and never put credentials in arguments or test IDs.
- A baseline is only as trustworthy as its source. Review changes to baselines, policies and workflows. GreenLie cannot prove that hostile test code or a compromised runner reported honestly.

Use `greenlie check --policy /path/to/trusted/config.json` to select a policy outside the working tree. The default policy is optional. Keep the selected file under trusted control. The action accepts a `policy` input.

Use `greenlie check --quiet-run` or the action's `quiet-run: 'true'` input to suppress raw pytest output. GreenLie still prints findings and writes evidence containing test IDs and arguments. Review those files before sharing.

The package currently accepts pytest 7 through 9. Use read-only workflow permissions for pull request checks and avoid passing secrets to test processes.

## Changelog

See [CHANGELOG.md](CHANGELOG.md) for release history, new features, improvements, bug fixes and security updates.

### Recent releases

- **v0.1.3** — GitHub Marketplace preparation, security improvements, trusted policies and quiet mode.
- **v0.1.2** — Improved CI reports, diagnostics and terminal output.
- **v0.1.1** — Initial release with pytest baseline comparison and GitHub Actions integration.

```  
### Reporting vulnerabilities

Please report security issues privately. Do not disclose vulnerability details publicly.

See [SECURITY](SECURITY.md) for reporting instructions.

## Contributing

Contributions are welcome! Found a bug or have an idea? Open an issue or submit a pull request.

Read [CONTRIBUTING](CONTRIBUTING.md) to get started.

## License

GreenLie is free and open-source software licensed under the [MIT License](LICENSE).

---

*If you find GreenLie useful, consider giving the repository a star.*
