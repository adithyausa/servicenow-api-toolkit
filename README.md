# ServiceNow API Toolkit

A beginner-friendly Python toolkit for reading records from a ServiceNow instance through the Table API. This is an independent community project, not an official ServiceNow product.

## Features

- Connect using credentials stored in environment variables.
- Check Table API connectivity.
- Read a single page of records.
- Fetch multiple pages with a configurable maximum record count.
- Select only the fields needed by your script.
- Run automated unit tests without a live ServiceNow instance.

## Requirements

- Python 3.9+
- A ServiceNow instance and an account authorized to use the Table API.

## Setup

Clone the repository and create a virtual environment:

```bash
git clone https://github.com/adithyausa/servicenow-api-toolkit.git
cd servicenow-api-toolkit
python -m venv .venv
```

Activate it:

```bash
# Windows PowerShell
.venv\\Scripts\\Activate.ps1

# macOS/Linux
source .venv/bin/activate
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

Copy `.env.example` to `.env` and enter your instance URL and integration account credentials. The `.env` file is ignored by Git.

Required variables:

- `SERVICENOW_INSTANCE`: instance URL, such as `https://example.service-now.com`
- `SERVICENOW_USERNAME`: integration username
- `SERVICENOW_PASSWORD`: integration password

Use a least-privilege account and a non-production instance while learning. Never commit credentials, tokens, customer data, or production exports.

## Run the example

```bash
python examples/query_incidents.py
```

The example checks connectivity and retrieves up to 200 active incidents in pages of 50. Change the query and selected fields to suit your authorized use case.

## Use the client

```python
from src.servicenow_client import ServiceNowClient

client = ServiceNowClient.from_environment()

# Fetch one page (up to 100 records).
records = client.get_records(
    table="incident",
    query="active=true",
    fields=("number", "short_description", "priority"),
    limit=25,
    offset=0,
)

# Fetch multiple pages, with a hard cap to keep requests bounded.
all_records = client.get_all_records(
    table="incident",
    query="active=true",
    fields=("number", "short_description", "priority"),
    page_size=100,
    max_records=500,
)
```

ServiceNow encoded queries are passed through as supplied. Only query tables and fields your account is authorized to access.

## Run tests

```bash
python -m pytest -q
```

Tests use mocked HTTP responses and do not require ServiceNow credentials or a live instance.

## Project structure

```text
servicenow-api-toolkit/
├── .github/
│   └── workflows/
│       └── tests.yml
├── examples/
│   └── query_incidents.py
├── src/
│   └── servicenow_client.py
├── tests/
│   └── test_client.py
├── .env.example
├── .gitignore
├── LICENSE
├── README.md
└── requirements.txt
```

## Contributing

Issues and pull requests are welcome. Please include tests for behavior changes. Do not submit secrets, proprietary scripts, customer information, or screenshots containing personal data.

## Roadmap

- Add optional retry/backoff handling for transient API failures.
- Add examples for additional ServiceNow tables.
- Add support for OAuth authentication.
- Explore an AI-assisted incident summarizer using sanitized sample data only.

## License

MIT. See [LICENSE](LICENSE).
