# ERP & Accounting Integrations Strategy

## Connector Architecture

```
ComplianceOS ──→ Connector Adapter ──→ ERP API
                    │
               [Sync Config]
                    │
               [Sync Log]
```

Each connector implements a standard interface:
- `sync_invoices(org_id, since)` → Pull invoices from ERP
- `push_invoices(org_id, invoices)` → Push extracted invoices to ERP
- `sync_vendors(org_id)` → Pull vendor master from ERP
- `sync_payments(org_id, since)` → Pull bank/payment data
- `push_reconciliation(org_id, result)` → Push reconciliation result

## Target ERPs

### Zoho Books
- **Auth**: OAuth 2.0
- **Base URL**: `https://books.zoho.com/api/v3`
- **Endpoints**:
  - `GET /invoices` — list invoices
  - `POST /invoices` — create invoice
  - `GET /contacts` — vendor list
  - `GET /bankaccounts/{id}/transactions` — bank transactions
- **Rate Limit**: 100 req/min per org

### Tally Solutions
- **Protocol**: XML over HTTP (Tally HTTP Server)
- **Format**: Tally XML request/response
- **Endpoints**:
  - `GET /ledger` — vendor/ledger data
  - `POST /voucher` — push invoice as voucher
  - `GET /voucher` — pull payment data
- **Note**: Requires Tally HTTP Server to be running on local network

### QuickBooks India
- **Auth**: OAuth 2.0
- **Base URL**: `https://quickbooks.api.intuit.com/v3`
- **Endpoints**:
  - `GET /company/{id}/vendor` — vendor list
  - `POST /company/{id}/purchase` — push expense
  - `GET /company/{id}/query` — custom SQL-like queries
- **Rate Limit**: 500 req/min

## Sync Configuration

```json
{
  "erp_type": "zoho_books",
  "org_id": "org-123",
  "config": {
    "client_id": "encrypted",
    "client_secret": "encrypted",
    "refresh_token": "encrypted",
    "organization_id": "zoho-org-id",
    "sync_frequency": "daily",
    "last_sync_at": "2024-01-15T10:00:00Z"
  },
  "sync_options": {
    "sync_invoices": true,
    "sync_vendors": true,
    "sync_payments": false
  },
  "enabled": true
}
```

## Schema

### ERPSyncConfig
| Field | Type | Description |
|-------|------|-------------|
| id | UUID | Primary key |
| org_id | FK | Tenant |
| erp_type | string | zoho_books, tally, quickbooks |
| config | JSON | Encrypted connection config |
| sync_options | JSON | What to sync |
| enabled | boolean | Whether active |
| created_at | datetime | |

### ERPSyncLog
| Field | Type | Description |
|-------|------|-------------|
| id | UUID | Primary key |
| org_id | FK | Tenant |
| config_id | FK | Parent config |
| sync_type | string | invoices, vendors, payments |
| status | enum | success, failed, partial |
| records_processed | int | |
| error_message | text | |
| created_at | datetime | |
