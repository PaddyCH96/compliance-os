# ComplianceOS Python SDK

Python client library for the [ComplianceOS](https://complianceos.dev) API — compliance intelligence, invoice processing, and risk scoring for Indian SMEs and D2C sellers.

## Installation

```bash
pip install compliance-os
```

Or install from source:

```bash
git clone https://github.com/compliance-os/compliance-os
cd compliance-os/sdks/python
pip install .
```

## Quick Start

```python
from compliance_os import ComplianceOS

client = ComplianceOS(api_key="your-api-key", base_url="https://api.complianceos.dev")

# List transactions for a month
transactions = client.transactions.list(month="2024-06")

# Get monthly compliance summary
summary = client.transactions.summary(month="2024-06")

# Check risk score
risk = client.risk.score(month="2024-06")

# Upload an invoice for processing
result = client.documents.upload(file_path="invoice.pdf")

# Ask the AI copilot a compliance question
answer = client.copilot.ask("What is my GST liability for June 2024?")
```

## Authentication

The SDK authenticates via the `X-API-Key` header. Pass your API key when creating the client:

```python
client = ComplianceOS(api_key="your-api-key")
```

API keys can be managed via the dashboard or the API keys resource:

```python
# Create a new key (requires admin)
new_key = client.api_keys.create(name="Production", scopes="read,write", rate_limit=120)

# List existing keys
keys = client.api_keys.list()

# Check usage
usage = client.api_keys.usage()
```

## Resources

| Resource | Description |
|---|---|
| `client.transactions` | Invoice transactions, monthly summaries, GSTR exports |
| `client.documents` | Document listing and detail retrieval |
| `client.risk` | Risk scoring, trending, and dimension breakdown |
| `client.anomalies` | Anomaly listing and resolution |
| `client.copilot` | AI-powered compliance assistant |
| `client.filing` | GSTR filing packages and approval workflow |
| `client.webhooks` | Webhook subscription CRUD and delivery logs |
| `client.vendors` | Vendor profiling, top/risky vendors, trends |
| `client.reconciliation` | Bank statement upload and matching |
| `client.api_keys` | API key lifecycle management |

## Error Handling

The SDK raises typed exceptions for different failure modes:

```python
from compliance_os import (
    ComplianceOSError,
    AuthenticationError,
    ScopeError,
    RateLimitError,
    ValidationError,
    NotFoundError,
)

try:
    transactions = client.transactions.list(month="2024-06")
except AuthenticationError:
    print("Invalid or missing API key")
except ScopeError:
    print("API key lacks required scope")
except RateLimitError:
    print("Rate limit exceeded — retry later")
except ValidationError as e:
    print(f"Invalid request: {e.message}")
except NotFoundError:
    print("Resource not found")
except ComplianceOSError as e:
    print(f"API error ({e.status_code}): {e.message}")
```

### Retry on Rate Limiting

The client automatically retries requests that receive a `429 Too Many Requests` response, up to 3 attempts with exponential backoff (1s, 2s, 4s).

## Context Manager

The client supports the context manager protocol for automatic cleanup:

```python
with ComplianceOS(api_key="your-key") as client:
    result = client.transactions.list(month="2024-06")
```

## Development

```bash
cd sdks/python
pip install -e ".[dev]"
```

### Running Tests

```bash
pytest tests/
```

## License

MIT
