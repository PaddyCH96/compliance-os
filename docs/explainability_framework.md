# Explainability Framework

## Core Principle
Every automated score, recommendation, or insight must answer three questions:
1. **Why** does this score exist?
2. **What** caused it?
3. **How** can it be improved?

## Reasoning Chain Structure

```json
{
  "score": 72,
  "label": "Moderate",
  "reasoning_chain": [
    {
      "step": 1,
      "rule": "VENDOR_CONCENTRATION",
      "description": "Top vendor represents 45% of total spend",
      "severity": "high",
      "transactions": ["tx-001", "tx-002"],
      "impact": -12,
      "recommendation": "Diversify supplier base. Consider splitting orders across multiple vendors."
    },
    {
      "step": 2,
      "rule": "TAX_MISMATCH",
      "description": "3 invoices have GST rate discrepancies",
      "severity": "medium",
      "anomalies": ["anom-001", "anom-002", "anom-003"],
      "impact": -8,
      "recommendation": "Verify GST rates on INV-004, INV-007, INV-009 with suppliers."
    }
  ],
  "total_impact": -28,
  "base_score": 100,
  "improvement_actions": [
    {"action": "Resolve 3 tax mismatches", "potential_improvement": "+8 points"},
    {"action": "Reduce vendor concentration below 40%", "potential_improvement": "+12 points"}
  ]
}
```

## Where Explainability Applies

| Feature | Explainability Output |
|---------|----------------------|
| Risk Score | Dimension breakdown with transaction links |
| Vendor Score | Factors affecting supplier reliability |
| Reconciliation Score | Unmatched items with reasons |
| Filing Readiness | Blockers with remediation steps |
| Copilot Response | Quoted source transactions and anomalies |
| Forecast | Historical data points and trend method |

## Confidence Scoring
Each reasoning chain step includes a `confidence` field (0.0-1.0):
- 1.0 = Direct database query result (factual)
- 0.8-0.9 = Aggregation with clear data
- 0.5-0.7 = Pattern-based inference
- < 0.5 = Insufficient data (not returned)
