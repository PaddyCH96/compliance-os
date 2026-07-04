# Public API Platform

## Versioning Strategy

API versioning via URL prefix: `/v1/`, `/v2/`

Current internal routes become versioned:
```
/v1/auth/login
/v1/upload/
/v1/transactions/
/v1/risk/score
/v1/reconciliation/reports
/v1/vendors/
/v1/copilot/ask
/v1/filing/packages
```

Version lifecycle:
- `v1` — current stable, backward-compatible changes only
- `v2` — next major, breaking changes allowed
- Deprecated versions get 6-month sunset notice

## Authentication Methods

### API Keys (for server-to-server)
- 32-character hex keys
- Scoped to specific resources (transactions:read, invoices:write)
- Rate limited per key
- Revocable

### OAuth 2.0 (for third-party apps)
- Authorization code flow
- Scopes-based permissions
- Refresh token support
- App registration required

### JWT (existing, for UI)
- Existing auth system
- Short-lived tokens (60 min)
- Used by frontend

## API Key Schema

### ApiKey
| Field | Type | Description |
|-------|------|-------------|
| id | UUID | Primary key |
| org_id | FK | Tenant |
| key_prefix | string | First 8 chars for identification |
| key_hash | string | SHA-256 of full key |
| name | string | Human-readable label |
| scopes | JSON | Array of permission scopes |
| rate_limit | int | Requests per minute |
| expires_at | datetime | Optional expiration |
| enabled | boolean | |
| last_used_at | datetime | |
| created_at | datetime | |

## Webhook System

### WebhookSubscription
| Field | Type | Description |
|-------|------|-------------|
| id | UUID | Primary key |
| org_id | FK | Tenant |
| url | string | HTTPS endpoint |
| events | JSON | Array of event types |
| secret | string | HMAC signing secret |
| enabled | boolean | |
| last_delivery_at | datetime | |
| created_at | datetime | |

### Supported Events
| Event | Payload | Description |
|-------|---------|-------------|
| document.processed | document_id, status, transaction_ids | Invoice processed |
| anomaly.detected | anomaly_id, rule, transaction_id | New anomaly |
| reconciliation.completed | statement_id, score | Bank rec done |
| workflow.created | workflow_id, type | New workflow |
| workflow.escalated | workflow_id, type | SLA breach |
| risk_score.updated | month, score | Risk recalculated |
| filing.package_ready | package_id, month | Filing ready |

### Delivery
- HTTP POST with JSON body
- HMAC-SHA256 signature in `X-ComplianceOS-Signature` header
- Retry up to 3 times with exponential backoff
- Delivery logs stored in WebhookEvent table

## Usage Quotas

| Tier | Requests/min | Concurrent | Webhooks | Data Retention |
|------|-------------|------------|----------|----------------|
| Free | 60 | 5 | 3 | 30 days |
| Pro | 600 | 50 | 20 | 90 days |
| Enterprise | 6000 | 500 | 100 | 365 days |

## Rate Limiting

Existing RateLimitMiddleware (Phase 3) extended with:
- Per-key rate limiting (in addition to per-IP)
- Tier-based limits
- Usage tracking in UsageRecord table

## Exposed Endpoints

All existing Phase 1-5 endpoints become available via the public API:

| Category | Endpoints |
|----------|-----------|
| Auth | POST /v1/auth/login, POST /v1/auth/register |
| Documents | POST /v1/upload/, GET /v1/documents/ |
| Transactions | GET /v1/transactions/, GET /v1/transactions/summary |
| Anomalies | GET /v1/anomalies/, PATCH /v1/anomalies/{id}/resolve |
| Reconciliation | POST /v1/reconciliation/upload, GET /v1/reconciliation/reports |
| Risk | GET /v1/risk/score, GET /v1/risk/trend |
| Vendors | GET /v1/vendors/, GET /v1/vendors/top |
| Filing | GET /v1/filing/packages, POST /v1/filing/packages |
| Copilot | POST /v1/copilot/ask |
| Dashboard | GET /v1/dashboard/posture, GET /v1/dashboard/metrics |
