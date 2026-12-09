# Security Policy

## Supported versions

Security fixes are intended for the latest code on the `main` branch. This project does not currently publish versioned releases.

## Reporting a vulnerability

Please do not report security vulnerabilities in public issues or pull requests.

Use GitHub's **Report a vulnerability** feature on this repository, if available, to send a private report to the maintainers. Include:

- A clear description of the issue and its potential impact.
- Steps to reproduce the issue or a minimal proof of concept.
- Any suggested mitigation, if known.

Please allow time for the maintainers to investigate before making a vulnerability public.

## Credential and data handling

- Never commit ServiceNow passwords, OAuth client secrets, access tokens, or API keys.
- Keep secrets in environment variables or an approved secrets manager.
- Use least-privilege ServiceNow roles and OAuth scopes.
- Do not send production incident data or personal information to an external AI service unless your organization has explicitly approved that processing.
- Rotate any credential that may have been exposed.
