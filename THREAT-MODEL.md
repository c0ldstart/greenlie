# GreenLie threat model

<!-- threat-model-format: 1 -->

This is a maintainer-review draft. The priorities and deployment assumptions below are inferred from the repository and should be confirmed by the owner.

This document covers the GreenLie Python CLI, pytest collector, JSON evidence format, GitHub Actions composite action, example workflow, and repository CI. It describes the security design and the limits users and maintainers should account for.

## Security goals

- Detect missing tests, new nonpassing outcomes, unhealthy test execution, and job regressions against reviewed evidence.
- Preserve trusted baselines and policy files during checks.
- Give CI an accurate result for the tests and changes it evaluates.
- Minimize the collection and disclosure of sensitive information in logs and evidence.
- Keep installation and workflow dependencies auditable.

GreenLie reports evidence of execution. The integrity of that evidence depends on the runner, Python interpreter, pytest plugins, project code and the origin of the baseline. GreenLie does not sandbox arbitrary Python code or provide cryptographic attestation of test execution.

## System and data flow

```mermaid
flowchart LR
    T[Reviewed base commit] --> B[Baseline and policy]
    P[Project checkout] --> R[Pytest collector subprocess]
    D[Python packages and plugins] --> R
    B --> C[GreenLie CLI]
    J[Optional CI job export] --> C
    P --> C
    C -->|Saved pytest arguments| R
    R -->|Test IDs and phase results| E[Temporary evidence]
    E --> C
    C --> F[Findings and exit status]
    C --> O[Current evidence and JSON report]
    O -. Optional upload .-> A[CI artifact storage]
    F --> G[GitHub Actions check]
```

The CLI reads the baseline and policy and captures configuration hashes before pytest starts. The subprocess executes pytest and records setup, call and teardown results. The CLI validates and compares the evidence, then reports results. The GitHub Actions composite action runs the same CLI.

The repository's own CI checks changed files, runs the test matrix when necessary and aggregates results into a summary job.

## Assets and trust boundaries

| Asset or input | Owner or origin | Security requirement |
| --- | --- | --- |
| Baseline and exceptions policy | Project maintainers | Review changes and select a trusted version for CI comparisons. |
| Test code, fixtures, plugins and configuration | Project checkout and installed packages | Treat as executable code with runner permissions. |
| Job export | Workflow owner or external export process | Obtain a complete export of comparable, completed runs. |
| Collector output, current evidence and report | Local process and filesystem | Validate structure and maintain provenance and freshness. |
| Workflow definitions and CI summary | Repository maintainers | Review modifications and ensure required results cover the relevant code. |
| Runner environment and credentials | User or CI platform | Restrict access to secrets and use minimal permissions. |
| Action references, wheels and dependencies | Upstream publishers and package indexes | Review versions, pin workflow actions and monitor advisories. |
| Logs and uploaded reports | Runner and artifact service | Avoid sensitive values and expose only information approved for sharing. |

The main trust boundaries are the transition from a reviewed base commit to a proposed change, the call from the CLI into executable tests, ingestion of baseline and job evidence, and publication of output to CI logs or artifacts. On the runner, a test process can have the same filesystem and network permissions as GreenLie.

## Threats and controls

| STRIDE category | Threat scenario | Control or security expectation |
| --- | --- | --- |
| Spoofing | Fabricated test evidence or job exports appear authentic. | Use a reviewed baseline and trustworthy evidence sources. Validate evidence fields and reject inconsistent outcomes. |
| Tampering | An unreviewed change alters tests, policy, baseline or workflow behavior. | Review these changes, use trusted base inputs and enforce an appropriate CI policy. Configuration hash changes provide a review signal. |
| Tampering | A stale or partial result is used for a newer change. | Generate fresh evidence per execution and associate test results with the revision they cover. Skip CI work only when the decision can be justified. |
| Repudiation | A verification result cannot be traced to its originating change. | Retain the relevant commit, workflow run, reviewed baseline version and report metadata where the project needs an audit trail. |
| Information disclosure | Test arguments, identifiers, job names, output or artifacts contain secrets. | Keep credentials out of these fields, suppress raw pytest output where appropriate and review evidence before sharing. |
| Denial of service | Large inputs, expensive plugins, long runs or runner queues delay checks. | Use subprocess and CI timeouts, control input sizes and monitor runner availability. |
| Elevation of privilege | Untrusted PR code or a compromised dependency runs with privileged runner access. | Use minimally privileged, isolated runners and read-only repository tokens for PR checks. Keep privileged secrets out of those jobs. |
| Tampering and elevation of privilege | A mutable action reference or compromised package changes executable code. | Pin reviewed action commits, review dependency updates and run advisory checks. |

## Deployment guidance

- Use a reviewed action commit in production workflows. For pull requests, load the trusted baseline and policy from the reviewed base commit into a separate runner directory.
- Use the `pull_request` event for ordinary checks. Avoid executing untrusted PR code in privileged workflows or on persistent runners containing sensitive credentials.
- Keep the repository token read-only where possible and disable credential persistence on checkout.
- Ensure the required CI check covers the proposed revision and fails if required execution or evidence collection cannot be completed. Review workflow and policy changes before merging.
- Use `quiet-run: 'true'` when pytest streams should be suppressed. Review baseline files, findings and reports for confidential identifiers before committing or uploading them. The example workflow makes report upload optional.
- Treat exit code 0 as verification of the supplied evidence and active policy. Codes 1 and 2 indicate a detected integrity problem or an operational or input error, respectively.

## Data and retention

GreenLie evidence contains test IDs, per-test outcomes and phase states, pytest arguments, configuration hashes and optional job names and conclusions. Reports include test counts and findings. These fields may contain confidential information when their source includes sensitive identifiers. Pytest and its plugins may produce additional logs or perform network operations.

Keep generated evidence in private local or runner storage. Commit only reviewed, non-sensitive baselines and policies. Use fresh output locations for separate runs. Set artifact access and retention to match project needs. The example workflow retains an explicitly enabled report upload for seven days.

## Maintenance and review

Review this model when changing evidence schemas, collection hooks, CLI arguments, workflow filters, summary checks, dependency requirements or upload behavior. Verify that healthy execution succeeds and missing tests, skipped tests, invalid evidence and operational failures produce the expected unsuccessful result. Include supported operating systems and dependency versions in release testing.

Report suspected vulnerabilities privately in accordance with [SECURITY.md](SECURITY.md). Keep reproduction details and incident-specific findings in a private maintainer review until remediation and coordinated disclosure.

## Principals

- P1 Pull request contributor. Controls proposed files, tests and configuration. Trust in code execution depends on the workflow's runner and permissions.
- P2 Workflow operator. Controls action inputs, baseline, policy and optional job exports. Trusted to choose reviewed inputs (assumed).
- P3 Maintainer. Controls merged code, releases and repository settings (assumed).
- P4 Package or action publisher. Controls distributed dependencies. Trust depends on the pinned revision and package provenance (assumed).

## Assets

- A1 Accurate test results and CI merge decisions.
- A2 Reviewed baseline and policy.
- A3 Runner credentials and confidential information in logs or evidence.
- A4 Availability of CI execution.

## Wanted

- W1 False verification of missing or incomplete tests (assumed). Where: S1, S2, S3. Why: test integrity is GreenLie's core purpose.
- W2 Unauthorized changes to baseline, policy or evidence (assumed). Where: S1, S2, S3. Why: they determine verification.
- W3 Disclosure of credentials or confidential evidence (assumed). Where: S1, S2, S3. Why: CI data can contain secrets.
- W4 Incorrect CI status or omission of relevant checks (assumed). Where: S3. Why: maintainers use checks to evaluate changes.

## Not wanted

No exclusions have been established by the owner.

## Validation

- V1 Identify the principal, controlled input, relevant trust boundary and observable effect.
- V2 Prefer isolated synthetic evidence or a disposable repository. Do not expose secrets or test production systems.

## Surfaces

### S1 CLI and evidence

- paths: `src/greenlie/**`
- reached by: P1, P2, P3
- input: Command arguments, policy, baseline, saved evidence, job exports and pytest results.
- invariants:
  - I1 Evidence must have a supported schema and consistent phase outcomes. Enforced: `src/greenlie/core.py` `validate`.
  - I2 Output paths must differ from declared input evidence and policy. Enforced: `src/greenlie/cli.py` `main`.
- sinks: Pytest execution, filesystem writes, terminal output and verification status.

### S2 Composite action and example

- paths: `action.yml`, `examples/**`
- reached by: P1, P2, P3, P4
- input: Action inputs, installed packages, project checkout and base commit.
- invariants:
  - I3 Quiet mode and nonempty output paths are validated. Enforced: `action.yml` verification step.
  - I4 The example obtains baseline and policy from the PR base commit. Enforced: `examples/greenlie-ci.yml` trusted-input step.
- sinks: Package installation, test execution, CI output and optional artifact upload.

### S3 Repository CI

- paths: `.github/workflows/**`
- reached by: P1, P3, P4
- input: Push and PR changes, dependency packages and workflow context.
- invariants:
  - I5 The summary rejects a failed change check or unsuccessful required test matrix. Enforced: `.github/workflows/tests.yml` `ci-summary`.
- sinks: Required status checks, runner execution and merge decisions.

## Global invariants

- G1 A verified result requires no error findings. Enforced: `src/greenlie/cli.py` `show`.
- G2 Pytest runs under the runner's privileges. This is a documented deployment boundary in `SECURITY.md`.
