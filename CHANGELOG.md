# Changelog

## Unreleased

- Run the CI matrix for every push and restrict documentation-only PR exclusions to named files.
- Reject incomplete job exports and unsupported job conclusions.
- Initialize reports as unverified before verification starts.
- Require pytest 9.0.3 or later within the 9.x series and Pygments 2.20.0 or later.
- Require Python 3.11 or later because Python 3.10 has reached end of life.
- Suppress raw pytest output in the action by default.

These dependency and job export requirements may require updates to existing environments and export files.

## 0.1.5

- Run the composite action with Python on Windows, macOS and Linux without requiring Bash.
- Install GreenLie and its declared dependencies together.
- Reject empty evidence paths and invalid quiet mode settings before running pytest.
- Document all five action inputs and provide a versioned pull request workflow.
- Feature the chameleon in the README and use a green eye for the Marketplace badge.

## 0.1.4

### Added
- Trusted policy selection through `--policy`.
- Quiet mode through `--quiet-run`.
- Configurable GitHub Actions evidence output paths.
- Nested pytest configuration tracking.
- Warnings for unknown policy keys and broad wildcard exceptions.
- Expanded regression tests for pytest 7, 8 and 9.

### Improved
- Test execution and evidence validation.
- Configuration drift detection.
- GitHub Actions integration and reliability.
- Trusted baseline and policy handling.
- Documentation and security guidance.

### Fixed
- Missing and inconsistent test phase evidence.
- Incorrect handling of optional policy files.
- Misleading CI regression checks.
- Stale evidence uploads in the example workflow.
- Duplicate documentation sections.

## 0.1.3

### Added
- GitHub Marketplace action metadata and branding.
- Linux, Windows and macOS test matrix with healthy and failing composite-action smoke tests.
- Security and privacy guidance for trusted baselines, runner permissions and evidence sharing.
- Git ignore rules for local logs, environment files, private keys and credential files.

### Changed
- Run the installed collector by file path to avoid importing a project-local module with the same name.
- Start the action's Python commands in isolated mode and reinstall the action's GreenLie package.
- Include the root action definition in configuration drift warnings.

### Fixed
- Escape control characters and workflow command delimiters in GreenLie findings and errors.

## 0.1.2

### Added
- Show baseline and current test counts and outcomes side by side.
- Report missing and added test IDs, plus error and warning totals.
- Provide actionable messages for missing baseline or current evidence and pytest timeouts.

### Changed
- Include the version and pytest exit status in the integrity report.
- Improve terminal colors and respect `NO_COLOR` and dumb terminals.
- Refresh README examples and diagnostics documentation.

## 0.1.1

### Added
- Initial tagged release of GreenLie, a Python CLI for checking pytest execution against a reviewed baseline.
- Add `init`, `snapshot`, `check`, `diff` and `report` commands.
- Detect missing tests, new skips, expected failures, unexpected passes and incomplete runs.
- Support explicit exceptions for intentional test removals and nonpassing outcomes.
- Compare exported GitHub Actions job results and warn about tracked configuration changes.
- Export JSON evidence and reports.
- Include a GitHub Actions composite action, CI example and automated tests.
- Document installation, quick start, exit codes, limitations and contributing.
