# Partner Portal

## Architecture

Partners (CA firms, accountants, consultants) manage multiple client organizations from a single account.

```
Partner User
     │
     ├── Client Org 1
     │     ├── access: full
     │     └── reporting: consolidated
     │
     ├── Client Org 2
     │     ├── access: readonly
     │     └── reporting: anomalies only
     │
     └── Client Org 3
           └── access: filing
```

## Models

### PartnerOrg
| Field | Type | Description |
|-------|------|-------------|
| id | UUID | Primary key |
| name | string | Partner firm name |
| contact_email | string | |
| contact_phone | string | |
| created_at | datetime | |

### ClientRelationship
| Field | Type | Description |
|-------|------|-------------|
| id | UUID | Primary key |
| partner_org_id | FK | Partner org |
| client_org_id | FK | Client org |
| access_level | enum | full, readonly, filing_only, anomalies_only |
| active | boolean | |
| created_at | datetime | |
| expires_at | datetime | Optional |

### PartnerUser
| Field | Type | Description |
|-------|------|-------------|
| id | UUID | Primary key |
| partner_org_id | FK | |
| user_id | FK User | Link to platform user |
| role | enum | admin, manager, viewer |
| created_at | datetime | |

## Access Control

Partner users authenticate normally via JWT. When they switch to a client context:
1. The system checks ClientRelationship for access level
2. All queries are scoped to the client org_id
3. Only permitted operations are allowed
4. Audit events record which partner accessed which client

## Consolidated Reporting

Partners can view aggregate data across all their clients:

```json
{
  "partner_id": "partner-123",
  "total_clients": 15,
  "active_clients": 12,
  "compliance_summary": {
    "clients_healthy": 8,
    "clients_moderate": 3,
    "clients_critical": 1
  },
  "clients": [
    {
      "id": "org-1",
      "name": "ABC Corp",
      "compliance_score": 82,
      "filing_readiness": 75,
      "open_anomalies": 3,
      "partner_access": "full"
    }
  ]
}
```

## Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | /v1/partner/clients | Add client relationship |
| GET | /v1/partner/clients | List managed clients |
| POST | /v1/partner/switch/{org_id} | Switch to client context |
| GET | /v1/partner/dashboard | Consolidated dashboard |
| GET | /v1/partner/report | Cross-client compliance report |
