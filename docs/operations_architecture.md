# Operations Architecture

## System Overview

```
                    ┌─────────────────────────────┐
                    │    Compliance Intelligence   │
                    │  (Phase 4 — Risk, Copilot)  │
                    └──────────┬──────────────────┘
                               │ triggers
                               ↓
                    ┌─────────────────────────────┐
                    │      Workflow Engine         │
                    │  (State machine + Tasks)     │
                    └──────────┬──────────────────┘
                               │ generates
                    ┌──────────┴──────────┐
                    ↓                     ↓
            ┌───────────────┐   ┌──────────────────┐
            │  Task Queue   │   │ Automated Actions │
            │  (assignments)│   │ (emails, alerts)  │
            └───────┬───────┘   └────────┬─────────┘
                    │                     │
                    └──────┬──────────────┘
                           ↓
                    ┌──────────────────────┐
                    │   Filing Operations  │
                    │  (Packages, Approve) │
                    └──────────┬───────────┘
                               ↓
                    ┌──────────────────────┐
                    │   ERP Integrations   │
                    │  (Zoho, Tally, QB)   │
                    └──────────────────────┘
```

## Data Flow

1. **Anomaly Detection** → triggers Workflow Instance
2. **Workflow Engine** → generates Tasks, assigns owners, sets SLA
3. **Automated Actions** → sends notifications on SLA breach, state change
4. **Task Completion** → transitions workflow state
5. **All workflows resolved** → Filing Readiness improved
6. **Filing Package** → approved → synced to ERP

## Tenant Isolation

All data is scoped by `org_id`. Workflow definitions can be:
- Global system defaults
- Customized per tenant (stored in tenant-specific config)

## Notification Channels

| Channel | Priority | Implementation |
|---------|----------|---------------|
| Email | All | SMTP via env config |
| In-app | All | Task list in API response |
| Slack (future) | Critical | Webhook |

## Configuration Model

```json
{
  "org_id": "org-123",
  "notifications": {
    "email_enabled": true,
    "smtp_host": "smtp.example.com",
    "slack_webhook": null
  },
  "workflow_defaults": {
    "missing_invoice_sla_hours": 48,
    "gst_mismatch_sla_hours": 72,
    "auto_escalate_after_hours": 120
  },
  "filing_defaults": {
    "reminder_days_before": 7,
    "required_approvals": 1
  }
}
```
