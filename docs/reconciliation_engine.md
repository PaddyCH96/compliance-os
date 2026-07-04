# Bank Reconciliation Intelligence

## Enhanced Matching

Existing matching (in reconciliation_service.py):
1. Exact amount match ±0.01 within 3 days
2. Fuzzy amount match ±5% within 7 days

Enhanced matching adds:
3. Reference number match (bank reference ↔ invoice number)
4. Vendor name match (bank description ↔ transaction.vendor_name)
5. Partial amount match (split payments across multiple invoices)
6. Round-number detection (suspicious if amounts are clean 1000/5000 etc.)

## Detection Capabilities

### Missing Invoice Detection
- Bank payment exists but no corresponding invoice transaction
- Identifies purchases made without proper documentation
- Flags for follow-up with vendor

### Unmatched Payment Detection
- Bank transaction not matched to any invoice
- Possible: personal expense, untracked purchase, data entry error

### Duplicate Payment Detection
- Same amount to same vendor within 7 days on bank statement
- Same reference number appearing twice

## Reconciliation Report

```json
{
  "overall_score": 85.5,
  "total_bank_transactions": 120,
  "matched": 98,
  "unmatched": 15,
  "missing_invoices": 5,
  "duplicate_payments": 2,
  "unmatched_payments": [
    {"date": "2024-01-15", "amount": 15000, "description": "UPI-PAY-REF123"}
  ],
  "missing_invoices_list": [
    {"amount": 25000, "vendor_hint": "ABC Corp", "bank_date": "2024-01-20"}
  ]
}
```

## Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/reconciliation/reports` | List reconciliation reports |
| GET | `/reconciliation/reports/{id}` | Full report with unmatched/missing details |
| GET | `/reconciliation/gaps` | Current reconciliation gaps across all periods |
