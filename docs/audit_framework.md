# Audit Trail & Governance Framework

## Architecture

All state changes, approvals, automated actions, and recommendation generations produce immutable audit events.

Events are stored in `audit_events` table (separate from the application `audit_logs` which tracks user actions).

## Event Categories

| Category | Examples | Retention |
|----------|----------|-----------|
| workflow | state transition, assignment, escalation | 3 years |
| task | create, assign, complete, cancel | 3 years |
| approval | approve, reject, request changes | 3 years |
| notification | email sent, SMS sent | 1 year |
| sync | ERP sync success, failure | 1 year |
| filing | package created, approved, rejected | 3 years |
| recommendation | risk score generated, action suggested | 1 year |
| config | notification config changed, sync config changed | 3 years |

## Event Schema

### AuditEvent
| Field | Type | Description |
|-------|------|-------------|
| id | UUID | Primary key |
| org_id | FK | Tenant |
| event_type | string | Category + action |
| source_type | string | workflow, task, etc. |
| source_id | string | ID of source entity |
| actor_id | FK User | Who performed the action |
| action | string | created, updated, transitioned, etc. |
| before_state | JSON | Snapshot before change |
| after_state | JSON | Snapshot after change |
| metadata | JSON | Extra context |
| immutable_hash | string | SHA-256 of content for tamper detection |
| created_at | datetime | |

## Immutability

Each event includes `immutable_hash` computed as:
```
SHA-256(org_id + event_type + source_id + before_state + after_state + created_at)
```

This enables tamper detection by recomputing the hash and comparing.

## Data Export

Events are exportable in JSON and CSV formats for external audit purposes.

## Querying

Events support search by:
- Date range
- Event type
- Source type + ID
- Actor
- Action
