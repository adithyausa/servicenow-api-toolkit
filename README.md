# ServiceNow API Toolkit

A beginner-friendly Python toolkit for reading records from a ServiceNow instance through the Table API. It includes basic authentication, OAuth client-credentials authentication, bounded pagination, automated tests, and a sample AI incident summarizer. This is an independent community project, not an official ServiceNow product.

## Features

- Connect using basic authentication or ServiceNow OAuth client credentials.
- Cache OAuth access tokens in memory and refresh them before expiry.
- Retry a Table API request once with a fresh token after an HTTP 401 response.
- Check Table API connectivity.
- Read one page or fetch multiple pages with a maximum record count.
- Select only the fields needed by your script.
- Run automated unit tests without a live ServiceNow instance.
- Summarize fabricated, sanitized incident examples with an LLM.

## Requirements

- Python 3.10+
- A ServiceNow instance and an account/application authorized to use the Table API.
- An OpenAI API key only if you want to run the optional AI summarization example.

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

Copy `.env.example` to `.env` and set only the credentials for the authentication method you intend to use. The `.env` file is ignored by Git.

## Authentication

### Basic authentication

Set these variables:

- `SERVICENOW_INSTANCE`: instance URL, such as `https://example.service-now.com`
- `SERVICENOW_USERNAME`: integration username
- `SERVICENOW_PASSWORD`: integration password

Use:

```python
from src.servicenow_client import ServiceNowClient

client = ServiceNowClient.from_environment()
```

### OAuth client credentials

Configure a ServiceNow OAuth application that supports the client-credentials grant. Set:

- `SERVICENOW_INSTANCE`
- `SERVICENOW_CLIENT_ID`
- `SERVICENOW_CLIENT_SECRET`
- `SERVICENOW_OAUTH_SCOPE` (optional)

Use:

```python
from src.servicenow_client import ServiceNowClient

client = ServiceNowClient.from_oauth_environment()
```

The client requests a token from `/oauth_token.do` and sends it as a Bearer token to the Table API. The token is cached in memory and reused until it reaches the refresh window (60 seconds before expiry by default, capped at 10% of the token lifetime for short-lived tokens). The client then requests a replacement token. If a Table API request returns HTTP 401, the client refreshes the token and retries that request once. Other HTTP errors are raised normally.

The token cache is local to the client instance and is not written to disk. If you create multiple client instances, each instance maintains its own token cache. Client-credentials authentication represents the application, not an interactive user. Keep the client secret on a trusted server, use least-privilege scopes, and never place it in browser or mobile code. See the [ServiceNow client credentials grant documentation](https://www.servicenow.com/docs/r/platform-security/authentication/client-credentials-grant.html).

## Read incident records

```bash
python examples/query_incidents.py
```

The example checks connectivity and retrieves up to 200 active incidents in pages of 50.

## Use pagination

```python
records = client.get_all_records(
    table="incident",
    query="active=true",
    fields=("number", "short_description", "priority"),
    page_size=100,
    max_records=500,
)
```

The page size is capped at 100 and the maximum record count is bounded. ServiceNow encoded queries are passed through as supplied. Only query tables and fields your account is authorized to access.

## AI incident summarization example

The repository includes `examples/summarize_incidents.py`. It uses fabricated demo records, allowlists a small set of fields, and sends only those synthetic records to the OpenAI API.

Set:

- `OPENAI_API_KEY`
- `OPENAI_MODEL` (optional; defaults to `gpt-6.2-astra`)

Run:

```bash
python examples/summarize_incidents.py
```

This example does not retrieve incidents from your ServiceNow instance. It is deliberately disconnected from live incident data so you can learn the AI workflow without exposing real records.

**Data protection:** Do not send real incident descriptions, customer details, employee information, credentials, secrets, or production data to an external AI service unless your organization has explicitly approved that use and the applicable data-processing controls. The field allowlist in the example is a basic safeguard, not a guarantee that arbitrary text is de-identified.

## Run tests

```bash
python -m pytest -q
```

Tests use mocked HTTP responses and do not require ServiceNow credentials, an OpenAI API key, or a live instance.

## Project structure

```text
servicenow-api-toolkit/
├── .github/
│   └── workflows/
│       └── tests.yml
├── examples/
│   ├── query_incidents.py
│   └── summarize_incidents.py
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
- Add configurable privacy filters for approved AI workflows.

## License

MIT. See [LICENSE](LICENSE).
