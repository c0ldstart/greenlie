# GreenLie 0.1.3 security review

## Local changes

- Add explicit policy selection through the CLI and action. Explicit paths must exist. Store trusted policies outside the checkout when possible.
- Add optional suppression of raw pytest output. Findings and JSON evidence can still contain sensitive data.
- Require setup, teardown and any required call phase before classifying a test as skipped or expected failing.
- Limit pytest dependencies to versions 7 through 9. Compatibility across the entire range remains unverified.

## Deployment guidance

Restore the baseline and policy from a trusted base commit. A pull request can change files in its own checkout. Use read only permissions and avoid giving secrets to tests or plugins. GreenLie cannot prove that a hostile process reported honestly.

Review artifacts before sharing. Test IDs, arguments and job names may contain sensitive information.

## Review limits

The earlier credential pattern scan found no matches in the reachable history at that time. External logs, published artifacts and installed dependencies were not scanned in this review.
