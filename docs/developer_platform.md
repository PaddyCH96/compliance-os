# Developer Platform

## API Documentation Portal

The existing OpenAPI docs at `/docs` are enhanced with:
- Authentication instructions (API key, OAuth, JWT)
- Rate limit headers documentation
- Webhook event format documentation
- SDK code snippets in Python, JavaScript, curl
- Error code reference
- Changelog

## SDK Patterns

### Python SDK
```python
from compliance_os import ComplianceOS

client = ComplianceOS(api_key="cos_key_...")
client.base_url = "https://api.complianceos.com/v1"

# Upload invoice
doc = client.upload.file("invoice.pdf")

# Get risk score
risk = client.risk.score(month="2024-01")
print(f"Score: {risk.overall_score}")

# Ask copilot
answer = client.copilot.ask("Why did my score drop?")
print(answer.response)
```

### JavaScript SDK
```javascript
import ComplianceOS from '@complianceos/sdk';

const client = new ComplianceOS({ apiKey: 'cos_key_...' });

const risk = await client.risk.score('2024-01');
console.log(`Score: ${risk.overall_score}`);
```

## Error Codes

| Code | HTTP Status | Meaning |
|------|-------------|---------|
| INVALID_API_KEY | 401 | API key invalid or expired |
| RATE_LIMITED | 429 | Too many requests |
| SCOPE_MISSING | 403 | Key lacks required scope |
| INVALID_WEBHOOK | 400 | Webhook URL not HTTPS |
| QUOTA_EXCEEDED | 429 | Monthly quota exhausted |
| ORG_SUSPENDED | 403 | Organization suspended |
| VALIDATION_ERROR | 400 | Request validation failed |

## Sandbox Environment

Sandbox mode:
- Enabled via `ENVIRONMENT=sandbox` config
- Separate database (sandbox_ prefix)
- Mock external integrations
- Test API keys with no rate limits
- Resetable data (POST /sandbox/reset)

## Integration Guides

| Guide | Content |
|-------|---------|
| Quick Start | API key setup, first API call |
| Invoice Ingestion | Upload and process invoices |
| Risk Scoring | Get and interpret risk scores |
| Reconciliation | Upload bank statements, match |
| Webhooks | Subscribe to events, handle callbacks |
| Custom Rules | Create no-code compliance rules |
| Partner Setup | Multi-client management |
| Data Export | Audit logs, filing packages |

## Changelog & Migration

API version changelog maintained at `/docs/changelog`:
- Deprecation notices
- Migration guides between versions
- Breaking change schedule
- Sunset dates for old versions
