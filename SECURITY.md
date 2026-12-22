# Security Policy

### Disclaimer

GreenLie is provided under the [MIT License](LICENSE), without warranty of any kind. To the extent permitted by applicable law, the authors and copyright holders are not liable for claims, damages or other liability arising from its use.

Users are responsible for reviewing their CI configuration, protecting credentials and verifying test results. GreenLie cannot guarantee that every test execution issue or security risk will be detected.

## Supported Versions

Security fixes are prioritized for the latest maintained GreenLie release.

## Reporting a Vulnerability

If you discover a security vulnerability, flaw, or potential data leak in GreenLie, please report it privately.

**Do not publicly disclose vulnerabilities through GitHub issues, pull requests, or discussions.**

### How to Report

1. Open the GreenLie GitHub repository.
2. Navigate to **Security**.
3. Select **Report a vulnerability** if private reporting is enabled.
4. Submit your report privately.

If private reporting is unavailable, contact the repository maintainer through a private channel.

### What to Include

- Affected GreenLie version
- Description of the vulnerability
- Steps to reproduce the issue
- Potential impact
- Suggested fix, if available

Never include real passwords, API keys, access tokens, or private keys in your report.

## Disclosure Policy

Please allow the maintainer reasonable time to investigate and address the vulnerability before publishing details.

We encourage coordinated disclosure and will work with reporters to understand and resolve valid security issues.

## Security Practices

- Keep baselines and policies under trusted control.
- Review changes to GitHub Actions workflows.
- Use minimal GitHub Actions permissions.
- Avoid exposing secrets to untrusted pull requests.
- Pin actions to reviewed commit SHAs.
- Review logs and reports before sharing them.

## Security Limitations

GreenLie executes pytest and project code with the permissions of the current environment.

Tests and plugins may access environment variables, files, and network resources. GreenLie cannot guarantee the integrity of evidence produced by hostile test processes.


## Thank You

Responsible security reports help keep GreenLie and its users safe. Thank you for contributing to the security of the project.
