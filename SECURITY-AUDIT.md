# GreenLie 0.1.5 security review

## Changes since 0.1.3

- Composite action steps now run via `python -I {0}` instead of Bash, removing shell-quoting exposure across Linux, macOS and Windows.
- Action inputs reject empty `baseline`, `output` and `report` paths, require `quiet-run` to be `true` or `false`, and pass arguments using `--option=value` form to prevent option-style values from being parsed as flags.
- `policy` defaults to empty in the action so projects without `.greenlie/config.json` run cleanly while explicit policy paths remain required.
- `examples/greenlie-ci.yml` extracts the base commit's baseline and policy into a fresh `$RUNNER_TEMP` directory outside the PR checkout, writes an explicit empty policy when the base commit lacks one, stores evidence outside the workspace, and gates report uploads behind `vars.GREENLIE_UPLOAD_REPORT == 'true'`.
- Third-party actions in `.github/workflows/tests.yml` and `examples/greenlie-ci.yml` are pinned to full commit SHAs.
- Evidence validation in `src/greenlie/core.py` enforces exact `int` schema, string keys/values in `configs`, valid single-entry `setup`/`call`/`teardown` phase lists, passing `setup` before `call`, and agreement between recorded `outcome` and `classify_phases(phases)`.
- `config_hashes()` and `load_jobs()` run before executing pytest and now track `pytest.toml`, `.pytest.toml`, nested `conftest.py` files (skipping build/env directories), `.github/actions/*/action.yml`/`.yaml`, and the active policy file under `.greenlie/config.json`.
- `printable()` escapes control characters and workflow command delimiters in findings, errors, saved baseline paths and policy warnings. The policy loader warns on unknown keys and wildcard-only patterns (`*`, `?`).
- CI covers pytest 7, 8 and 9 across Python 3.10 and 3.12 on Ubuntu, plus pytest 9 on Windows and macOS.

## Deployment guidance

Restore the baseline and policy from a trusted base commit into a directory outside the pull request checkout. Pin `c0ldstart/greenlie` to a reviewed full commit SHA in production workflows. Use `permissions: contents: read` and keep privileged secrets out of untrusted pull request runs.

Set `quiet-run: 'true'` in CI to suppress raw pytest output, and review reports before enabling `GREENLIE_UPLOAD_REPORT`. Test IDs, arguments and job names may contain sensitive information.

## Known limitations and notes

- Tests, plugins and dependency installation execute with runner permissions and are not sandboxed. A compromised runner or hostile test process can alter the temporary collector output file, monkeypatch `Collector`, read environment variables, or make network calls.
- `action.yml` installs GreenLie via `pip install` without `--force-reinstall`; if the same version string is already installed in the runner Python, pip may retain it rather than replacing it with a newer commit sharing that version.
- `action.yml` defaults `quiet-run` to `'false'`, so raw pytest stdout/stderr is unescaped unless callers opt into quiet mode.
- `CONFIG_CHANGED` produces a warning (exit code `0`) and requires human review.
- `examples/greenlie-ci.yml` references `c0ldstart/greenlie@v0.1.5` as a readable example; production workflows should pin a full commit SHA.

## Review scope and limits

Scanned all 20 tracked files and 45 reachable commits at `5a83453` for common credential patterns (AWS, GitHub, OpenAI, Slack, Google, private keys, JWTs and generic secret assignments): **0 matches found**.

External CI logs, published artifacts, transitive PyPI dependencies, and GitHub repository settings (branch protection, Actions permissions, private vulnerability reporting) were not scanned or verified in this review.
