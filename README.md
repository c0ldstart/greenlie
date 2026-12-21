# GreenLie

**Your CI is green. But is it telling the truth?**

GreenLie is a local-first Python CLI that compares actual pytest execution with a trusted baseline. It detects silent test removals, new skips and expected failures, incomplete executions, and optional CI job regressions. No LLM, API key, or telemetry.

## Install from source

Requires Python 3.10+.

```bash
python -m pip install .
```

Run in the root of your project, in the same environment you normally use to run pytest. Only run against trusted code: pytest imports and executes project code.

```bash
greenlie init
greenlie snapshot -- -q tests/
greenlie check
```

Create the snapshot from a reviewed, healthy branch and commit `.greenlie/baseline.json` and `.greenlie/config.json`. By default, check reuses the exact pytest arguments from the baseline.

Example (illustrative):

```text
GREENLIE | CI integrity report
Baseline: 150 tests | Current: 130 tests
Outcomes: passed=125, skipped=5
[ERROR] MISSING_TEST: tests/test_auth.py::test_expired_token
[ERROR] NEW_NONPASSING: tests/test_api.py::test_timeout: skipped
pytest exit: 0
GreenLie: FAILED
```

## Commands

| Command | Behavior |
| --- | --- |
| `greenlie init` | Write an empty policy |
| `greenlie snapshot -- -q` | Run pytest and save healthy evidence |
| `greenlie snapshot --force -- -q` | Replace a reviewed baseline explicitly |
| `greenlie check` | Run and compare, save current evidence |
| `greenlie diff` / `greenlie report` | Compare stored artifacts without running tests |
| `greenlie check --report-json .greenlie/report.json` | Export machine-readable findings |

Pass `--baseline PATH` for a different trusted snapshot, `--output PATH` for current evidence, and `--timeout SECONDS` for execution limit. Exit codes: 0 verified, 1 integrity regression/unhealthy run, 2 invalid inputs or operational failure.

## Intentional removals or skips

Prefer reviewing and replacing the baseline in a dedicated change. For temporary exceptions use `.greenlie/config.json`:

```json
{
  "allow_missing": ["tests/test_legacy.py::test_old_api"],
  "allow_nonpassing": ["tests/test_network.py::test_service"]
}
```

Entries support * and ? wildcards; brackets are literal so parametrized pytest IDs match correctly. Prefer exact IDs. Exceptions never suppress failed/incomplete executions or a nonzero pytest exit. A baseline can contain existing reviewed skips/xfails but must include at least one fully passing test.

## CI job evidence (optional)

Export **completed jobs from a single workflow run/attempt**, with uniquely named matrix jobs. GreenLie accepts a full GitHub Jobs API JSON response or a flat array of job objects with `name` and `conclusion`. It checks that previously successful jobs still succeed, including matrix entries. Capture comparable exports with all pages; truncated responses and duplicate names are rejected.

```bash
greenlie snapshot --jobs-json baseline-jobs.json -- -q
greenlie check --jobs-json current-jobs.json
```

Job auditing is offline and optional. GreenLie does not automatically query GitHub or inspect a workflow before it finishes. See [the example workflow](examples/greenlie-ci.yml) for test integrity gating. A [composite action](action.yml) is included; after publishing this repository, consumers can reference its reviewed commit SHA instead of installing the CLI manually. Set up Python and the target project dependencies first. The workflow template assumes GreenLie is installed; for other projects install the GreenLie wheel separately.

## Trust model and limitations

- A baseline is evidence of an observed healthy run, not proof of correctness or expected assertions. Review the baseline, policy, workflow and tool version independently; never automatically rebaseline on a pull request.
- Use a protected, trusted baseline/configuration in CI; untrusted project code can tamper with evidence or the runner. This is a regression guard, not a sandbox or adversarial attestation.
- Compare the same environment and pytest selection; parameter IDs and renamed tests may require review. Run serial pytest, not xdist or rerun plugins. Only pytest is supported.
- Existing expected skips/xfails are permitted, new ones flagged; non-strict XPASS fails the integrity check. Config file changes are warnings. Root config and GitHub workflow hashes are tracked; nested conftest files and arbitrary runtime configuration are not comprehensively audited.
- Node IDs can include parameter values. Do not put secrets in test IDs or publish sensitive evidence.
- No live GitHub job fetching, coverage analysis, assertion-quality analysis, or proof of all intended behavior. The project is an MVP, not a replacement for pytest.

## Development

```bash
python -m pip install -e .
python -m pytest -q
```

MIT licensed.
