# Changelog

## 0.1.4 (unreleased)

- Add explicit policy selection, quiet mode and configurable action evidence output.
- Reject missing, malformed or contradictory phase evidence. Regenerate phase-free baselines from reviewed code.
- Capture job exports, configuration and the effective policy before pytest starts.
- Track nested pytest configuration and local actions. Warn about unknown policy keys and broad wildcards.
- Use temporary directories for trusted inputs and fresh reports in the pull request example.
- Pin workflow actions to commit SHAs and exercise pytest 7, 8 and 9 in CI.
- Require the expected skip finding in the action smoke test.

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
