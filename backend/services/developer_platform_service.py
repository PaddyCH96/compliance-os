import logging
from typing import Optional
from sqlalchemy.orm import Session

import config

logger = logging.getLogger(__name__)


def is_sandbox() -> bool:
    return config.ENVIRONMENT == "sandbox"


def get_sdk_snippets(language: str = "python") -> dict:
    snippets = {
        "python": {
            "setup": """
from compliance_os import ComplianceOS

client = ComplianceOS(api_key="cos_...")
client.base_url = "https://api.complianceos.com/v1"
""",
            "upload": """
# Upload and process an invoice
doc = client.upload.file("invoice.pdf")
print(f"Document: {doc.id}, Status: {doc.status}")
""",
            "risk_score": """
# Get compliance risk score for a month
risk = client.risk.score(month="2024-01")
print(f"Score: {risk.overall_score}/100")
print(f"Label: {risk.label}")
for action in risk.improvement_actions:
    print(f"- {action['action']}")
""",
            "reconciliation": """
# Get reconciliation gaps
gaps = client.reconciliation.gaps()
print(f"Unmatched: {gaps.total_unmatched}")
print(f"Missing invoices: {gaps.total_missing_invoices}")
""",
            "copilot": """
# Ask the compliance copilot
answer = client.copilot.ask("Why did my score drop?")
print(answer.response)
for source in answer.sources:
    print(f"Source: {source.type} - {source.id}")
""",
        },
        "javascript": {
            "setup": """
import ComplianceOS from '@complianceos/sdk';

const client = new ComplianceOS({ apiKey: 'cos_...' });
""",
            "upload": """
const doc = await client.upload.file('invoice.pdf');
console.log(`Document: ${doc.id}, Status: ${doc.status}`);
""",
            "risk_score": """
const risk = await client.risk.score('2024-01');
console.log(`Score: ${risk.overall_score}/100`);
""",
            "reconciliation": """
const gaps = await client.reconciliation.gaps();
console.log(`Unmatched: ${gaps.total_unmatched}`);
""",
        },
        "curl": {
            "setup": """
# Set your API key
API_KEY="cos_..."
BASE="https://api.complianceos.com/v1"
""",
            "upload": """
# Upload an invoice
curl -X POST "$BASE/upload/" \\
  -H "Authorization: Bearer $API_KEY" \\
  -F "file=@invoice.pdf"
""",
            "risk_score": """
# Get risk score
curl "$BASE/risk/score?month=2024-01" \\
  -H "Authorization: Bearer $API_KEY"
""",
        },
    }
    return snippets.get(language, snippets["python"])


def get_quickstart_guide() -> str:
    return """# ComplianceOS API Quickstart

## 1. Get an API Key

Go to ComplianceOS Dashboard → Settings → API Keys → Create Key.
Choose appropriate scopes and rate limits.

## 2. Make Your First API Call

```bash
curl https://api.complianceos.com/v1/health \\
  -H "Authorization: Bearer cos_your_api_key_here"
```

## 3. Upload an Invoice

```bash
curl -X POST https://api.complianceos.com/v1/upload/ \\
  -H "Authorization: Bearer cos_your_api_key_here" \\
  -F "file=@invoice.pdf"
```

## 4. Check Risk Score

```bash
curl https://api.complianceos.com/v1/risk/score?month=2024-01 \\
  -H "Authorization: Bearer cos_your_api_key_here"
```

## 5. Set Up Webhooks

Configure webhooks to receive real-time events:
- document.processed — invoice processing complete
- anomaly.detected — new compliance issue
- risk_score.updated — score recalculated

See the Webhook Guide for details.
"""


def get_error_codes() -> list[dict]:
    return [
        {"code": "INVALID_API_KEY", "http_status": 401, "description": "API key is invalid or expired"},
        {"code": "RATE_LIMITED", "http_status": 429, "description": "Too many requests. Check Retry-After header"},
        {"code": "SCOPE_MISSING", "http_status": 403, "description": "API key lacks required permission scope"},
        {"code": "INVALID_WEBHOOK", "http_status": 400, "description": "Webhook URL must use HTTPS"},
        {"code": "QUOTA_EXCEEDED", "http_status": 429, "description": "Monthly API quota exhausted"},
        {"code": "VALIDATION_ERROR", "http_status": 400, "description": "Request validation failed"},
        {"code": "NOT_FOUND", "http_status": 404, "description": "Resource not found"},
        {"code": "INTERNAL_ERROR", "http_status": 500, "description": "Internal server error"},
    ]


def reset_sandbox(db: Session) -> dict:
    if not is_sandbox():
        return {"error": "Reset is only available in sandbox mode"}
    try:
        import database
        models.Base.metadata.drop_all(bind=database.engine)
        models.Base.metadata.create_all(bind=database.engine)
        return {"status": "reset", "message": "Sandbox data has been reset"}
    except Exception as e:
        logger.error("Sandbox reset failed: %s", str(e))
        return {"error": f"Reset failed: {str(e)}"}
