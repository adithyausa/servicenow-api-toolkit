# ServiceNow API Toolkit

A small, beginner-friendly Python project for connecting to a ServiceNow instance through its Table API. It includes a connection check and a safe example for reading incident records.

> This is an independent community project, not an official ServiceNow product.

## Features

- Connect to a ServiceNow instance using environment variables.
- Check connectivity with a lightweight incident query.
- Read a limited number of incident records.
- Keep credentials out of source code and Git history.

## Requirements

- Python 3.9+
- A ServiceNow instance and an account authorized to use the Table API.

## Setup

1. Clone this repository.
2. Create and activate a virtual environment.
3. Install dependencies:

   ```bash
   python -m venv .venv
   # Windows:
   .venv\\Scripts\\activate
   # macOS/Linux:
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

4. Copy `.env.example` to `.env` and fill in your instance URL and credentials.
5. Run the example:

   ```bash
   python examples/query_incidents.py
   ```

The `.env` file is ignored by Git. Never commit credentials, tokens, customer data, or exports.

## Configuration

Set these environment variables before running the example:

- `SERVICENOW_INSTANCE`: your instance base URL, such as `https://example.service-now.com`
- `SERVICENOW_USERNAME`: a dedicated integration account
- `SERVICENOW_PASSWORD`: its password

Use a least-privilege account and a non-production instance while learning. Your instance administrator may need to enable or authorize API access.

## Example output

The script prints a small set of incident fields. Actual results depend on your instance permissions and data.

## Project structure

```text
servicenow-api-toolkit/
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

## Roadmap

- Add pagination support.
- Add automated tests with mocked HTTP responses.
- Add examples for other tables with explicit allowlists.
- Explore an AI-assisted incident summarizer using sanitized sample data only.

## Contributing

Issues and pull requests are welcome. Please do not include secrets, proprietary scripts, customer information, or screenshots containing personal data.

## License

MIT. See `LICENSE`.