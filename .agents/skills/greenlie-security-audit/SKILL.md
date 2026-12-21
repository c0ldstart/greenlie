---
name: greenlie-security-audit
description: Review GreenLie for credential leaks, unsafe CI execution, evidence tampering and misleading verification results. Use when auditing security or reviewing changes to the CLI and action.
---

# GreenLie security audit

1. Read the changed code, action, workflows and examples. Trace inputs from policy, baseline, pytest and job exports to logs and files.
2. Check that pull requests cannot silently replace trusted policy or baselines in the documented workflow. Treat test code and plugins as executable code.
3. Review output paths, shell quoting, subprocess calls, control characters and dependency installation.
4. Check whether missing, skipped, incomplete or malformed evidence can produce a verified result.
5. Inspect tracked files and reachable history for credential patterns. Report paths and types only. Never print secret values.
6. Record findings with severity, file location, impact and a small proposed fix. Separate confirmed defects from deployment risks.
7. Run tests only when requested. State what was inspected and what remains unverified.
