# Filing Workflows

## Filing Operations Flow

```
Month End Trigger
       ↓
Generate Filing Readiness Report (Phase 4 P5)
       ↓
Create Filing Package
       ↓
Pre-filing Validation
  ├─ All anomalies reviewed?
  ├─ All documents uploaded?
  ├─ All transactions reconciled?
  └─ Risk score acceptable?
       ↓
Approval Workflow
  ├─ Accountant reviews → Approve / Request Changes
  └─ Admin reviews → Approve / Reject
       ↓
Generate Filing Bundle
  ├─ GSTR-1 summary (sales)
  ├─ GSTR-3B summary (returns)
  └─ Reconciliation statement
       ↓
Export & Sync (optional → ERP)
```

## Filing Package

A filing package bundles all data needed for a GST filing period:

```json
{
  "id": "fp-123",
  "org_id": "org-abc",
  "month": "2024-01",
  "status": "in_review",
  "compliance_score": 82,
  "sections": {
    "sales_summary": { "total": 1250000, "b2b": 980000, "b2c": 270000 },
    "itc_summary": { "eligible": 185000, "blocked": 12000 },
    "reconciliation": { "matched": 45, "unmatched": 3 },
    "anomalies": { "total": 5, "unresolved": 2 }
  },
  "validation": {
    "passed": true,
    "warnings": ["3 unmatched bank transactions"],
    "errors": []
  },
  "approvals": [
    { "user": "accountant@org.com", "status": "approved", "at": "..." }
  ],
  "export_url": "/filing/packages/fp-123/export"
}
```

## Schema Changes

### FilingPackage
| Field | Type | Description |
|-------|------|-------------|
| id | UUID | Primary key |
| org_id | FK | Tenant |
| month | string | YYYY-MM |
| status | enum | draft, in_review, approved, rejected, filed |
| sections | JSON | Sales, ITC, reconciliation data |
| validation | JSON | Validation results |
| created_by | FK User | |
| approved_by | FK User | Who approved |
| created_at | datetime | |
| filed_at | datetime | |

### FilingApproval
| Field | Type | Description |
|-------|------|-------------|
| id | UUID | Primary key |
| package_id | FK | Filing package |
| user_id | FK | Approver |
| status | enum | approved, rejected, changes_requested |
| comments | text | |
| created_at | datetime | |
