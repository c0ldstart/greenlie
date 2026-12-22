<p align="center">
  <img src="https://raw.githubusercontent.com/c0ldstart/greenlie/598bb578e630f2a427d89703e0db9f3d04feb525/assets/greenlie-logo.png" alt="GreenLie chameleon" width="150">
</p>

<h1 align="center">GreenLie</h1>

<p align="center">
  <em>Your CI is green. But is it telling the truth?</em>
</p>
<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11%2B-89B4FA?style=flat-square&labelColor=1E1E2E&logo=python&logoColor=89B4FA" alt="Python">
  <img src="https://img.shields.io/badge/License-MIT-A6E3A1?style=flat-square&labelColor=1E1E2E" alt="License">
  <img src="https://img.shields.io/badge/Version-v0.1.5-CBA6F7?style=flat-square&labelColor=1E1E2E" alt="Version">
  <a href="https://github.com/c0ldstart/greenlie/actions/workflows/tests.yml">
    <img src="https://img.shields.io/github/actions/workflow/status/c0ldstart/greenlie/tests.yml?branch=main&style=flat-square&label=CI&labelColor=1E1E2E" alt="CI status">
  </a>
</p>

GreenLie is a Python CLI that catches silent test regressions. It checks whether the tests that ran successfully before are still running today.

No AI. No API keys. Just evidence.

## Why GreenLie?

Imagine your project has 150 tests. After a code change, 20 disappear and 5 are skipped. The remaining 125 pass, so CI can still show a green checkmark.

GreenLie compares individual tests against a trusted baseline and flags unexpected changes.

```text
$ greenlie check

GREENLIE v0.1.5 | CI integrity report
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

Requires Python 3.11 or later and pytest 9.0.3 through 9.x. Clone or download this repository and open a terminal in its root:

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

When a valid report path is supplied, a check initializes it as unverified before running tests. Operational failures leave an unverified report when the destination is writable. Always check the exit code and use a fresh report path for each run.

## GitHub Actions

Use GreenLie alongside your existing tests to catch unexpected changes in execution.

This repository includes a [GitHub Actions example](examples/greenlie-ci.yml) and a [composite action](action.yml). Set up Python and install your project's test dependencies first. The action installs GreenLie and runs pytest using the baseline's saved arguments.

For a trusted checkout with a reviewed baseline, add this step after Python and your test dependencies are ready.

```yaml
- name: Verify pytest execution
  uses: c0ldstart/greenlie@v0.1.5
  with:
    quiet-run: 'true'
```

For pull requests, use the [complete workflow](examples/greenlie-ci.yml) to load the baseline and policy from the base commit. Pin the action to a reviewed full commit SHA in production. A regression fails the step.

| Input | Default | Purpose |
| --- | --- | --- |
| `baseline` | `.greenlie/baseline.json` | Reviewed baseline with saved pytest arguments |
| `policy` | Empty | Use `.greenlie/config.json` if present. An explicit file must exist. |
| `quiet-run` | `'true'` | Set to `'false'` to show raw pytest output |
| `output` | `.greenlie/current.json` | Current test evidence |
| `report` | `.greenlie/report.json` | JSON findings and verification status |

You can also compare exported, completed job data:

```bash
greenlie snapshot --jobs-json baseline-jobs.json -- -q
greenlie check --jobs-json current-jobs.json
```

Use complete job exports from comparable workflow runs with unique job names. No live GitHub API connection is required.
API-shaped exports must include an integer `total_count` matching the number of jobs. Jobs with a status must be completed and all jobs must have a supported conclusion.

## Trusted policies and quiet mode

Select a policy file from a trusted location. Explicit policy paths must exist.

```bash
greenlie check --policy /path/to/trusted/config.json --quiet-run
```

Quiet mode suppresses raw pytest output. Findings and JSON evidence may still contain sensitive test IDs and arguments.

The action accepts `policy` and `quiet-run`. For pull requests, follow the [workflow example](examples/greenlie-ci.yml) to read both trusted files from the base commit. If that commit has no policy, the example uses an empty policy. It stores fresh evidence in a temporary directory using the `output` and `report` inputs.

Saved test records must include pytest phase data. If an older tool omitted phases, regenerate the baseline from the reviewed source.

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

GreenLie is designed to run locally and in CI without telemetry, AI services or API keys.

### Disclaimer

GreenLie is provided under the [MIT License](LICENSE), without warranty of any kind. To the extent permitted by applicable law, the authors and copyright holders are not liable for claims, damages or other liability arising from its use.

Users are responsible for reviewing their CI configuration, protecting credentials and verifying test results. GreenLie cannot guarantee that every test execution issue or security risk will be detected.

### Security practices

- Keep baselines and policies under trusted control.
- Review changes to baselines, policies and workflows.
- Use read only GitHub Actions permissions where possible.
- Never expose privileged credentials to untrusted pull requests.
- Keep secrets out of test IDs, pytest arguments and reports.
- Review baseline files before committing them. They include pytest arguments and test IDs.
- The example workflow keeps evidence on the runner by default. Set the repository variable `GREENLIE_UPLOAD_REPORT` to `true` to upload only the JSON report for seven days.
- Review logs and artifacts before sharing them.
- Pin GitHub Actions to reviewed commit SHAs.

### Security limitations

- Tests, plugins and dependency installation can execute code with runner permissions.
- Tests and plugins may access environment variables and the network.
- GreenLie does not sandbox test processes.
- A compromised runner or hostile test process can alter evidence.
- Configuration changes generate warnings and require human review.
- Git ignore rules do not protect files already tracked by Git.


### Reporting vulnerabilities

Please report security issues privately. Do not disclose vulnerability details publicly.

See [SECURITY](SECURITY.md) for reporting instructions.

## Changelog

See [CHANGELOG](CHANGELOG.md) for release history, new features, improvements, bug fixes and security updates.

### Recent releases

- **v0.1.5** - Main Release, Portable action steps and input validation.
- **v0.1.4** - Trusted policies, quiet mode and stricter evidence validation.
- **v0.1.3** - Action branding, collector fixes and cross-platform CI.
- **v0.1.2** - Improved CI reports, diagnostics and terminal output.
- **v0.1.1** - Initial release with pytest baseline comparison and GitHub Actions integration.


## Contributing

Contributions are welcome! Found a bug or have an idea? Open an issue or submit a pull request.

Read [CONTRIBUTING](CONTRIBUTING.md) to get started.

## License

GreenLie is free and open-source software licensed under the [MIT License](LICENSE).

---

*If you find GreenLie useful, consider giving the repository a star.*
