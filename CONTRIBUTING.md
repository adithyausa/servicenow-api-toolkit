# Contributing

Thanks for considering a contribution to ServiceNow API Toolkit.

## Before you start

- Check the open issues and existing pull requests to avoid duplicating work.
- For a substantial change, open an issue first to discuss the proposed approach.
- Keep changes focused and explain the problem they solve.

## Development setup

Use Python 3.10 or newer.

```bash
git clone https://github.com/adithyausa/servicenow-api-toolkit.git
cd servicenow-api-toolkit
python -m venv .venv
python -m pip install -r requirements.txt
python -m pytest -q
```

## Pull requests

- Include or update tests for behavior changes.
- Update the README when commands, configuration, or public behavior changes.
- Keep examples safe to run with synthetic data.
- Do not include credentials, tokens, customer data, employee data, or proprietary code.
- Describe what changed, why it changed, and how you tested it.
- Link the related issue when one exists.

By submitting a contribution, you agree that your contribution is provided under the repository's MIT license.
