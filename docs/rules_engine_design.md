# Rules Engine

## Architecture

Custom rules run alongside built-in compliance rules. Each rule is evaluated during anomaly detection and contributes to the risk score.

## Rule Types

| Type | Description | Example |
|------|-------------|---------|
| amount_threshold | Flag transactions above a value | "Flag all expenses > ₹5,00,000" |
| gstin_validation | Require GSTIN from certain vendors | "Require GSTIN from all IT vendors" |
| vendor_blacklist | Flag transactions from specific vendors | "Flag transactions from vendor ABC" |
| hsn_restriction | Require specific HSN codes per category | "Electronics must have HSN 85xxxx" |
| date_range | Restrict transactions in a date range | "No back-dated invoices from last quarter" |
| approval_required | Require approval above threshold | "Approval needed for > ₹1,00,000" |
| custom_formula | Custom scoring formula | "Score = total_gst / total_amount > 0.20" |

## Rule Model

### CustomRule
| Field | Type | Description |
|-------|------|-------------|
| id | UUID | Primary key |
| org_id | FK | Tenant |
| name | string | Human-readable name |
| description | text | |
| rule_type | string | Type identifier |
| enabled | boolean | |
| severity | enum | critical, high, medium, low |
| conditions | JSON | Rule conditions (type-specific) |
| actions | JSON | What happens when triggered |
| priority | int | Evaluation order (lower = first) |
| created_by | FK User | |
| created_at | datetime | |

### Conditions Schema (JSON)
```json
{
  "field": "total_amount",
  "operator": "greater_than",
  "value": 500000
}
```

Supported operators: `equals`, `not_equals`, `greater_than`, `less_than`, `contains`, `in`, `not_in`, `between`, `regex`

### Actions Schema (JSON)
```json
{
  "create_anomaly": true,
  "severity": "high",
  "description_template": "Transaction from {{vendor_name}} exceeds {{threshold}}",
  "block_processing": false,
  "notify_users": ["accountant@org.com"],
  "create_workflow": "missing_invoice"
}
```

## Evaluation Engine

1. Built-in rules run first (anomaly_service.py)
2. Custom rules for the org are loaded
3. Each custom rule is evaluated against the transaction
4. Matched rules create anomalies and/or trigger workflows
5. Anomalies are persisted to the anomalies table (same as built-in)

## No-Code Configuration

Rules are configured via a JSON editor in the UI. The schema validates:
- Correct rule type for the conditions
- Valid operators for the field type
- Required action parameters

## Audit Trail

All rule changes are logged via the AuditEvent system (Phase 5 P6):
- Rule created, updated, enabled/disabled
- Before/after snapshots of rule config
- Actor information
