# Compliance Risk Engine

## Scoring Dimensions

| Dimension | Weight | Data Source | Scoring Logic |
|-----------|--------|-------------|---------------|
| Missing GSTIN | 15% | Transaction.gstin | % of transactions with missing GSTIN in period |
| Duplicate Invoices | 15% | Anomaly (RULE_DUPLICATE_INVOICE) | Count of unresolved duplicate anomalies |
| Abnormal Spending | 10% | Anomaly (RULE_ABNORMAL_SPENDING) | Count of unresolved spending anomalies |
| Revenue Anomalies | 15% | Anomaly (RULE_REVENUE_SPIKE) | Count of unresolved revenue anomalies |
| Vendor Concentration | 10% | Transaction aggregation | Gini coefficient of vendor spend distribution |
| Tax Mismatch | 20% | Anomaly (RULE_GST_MISMATCH, RULE_HSN_MISMATCH) | Count of unresolved tax anomalies |
| Filing Risk | 15% | Reconciliation gap + unreconciled transactions | % of transactions reconciled |

## Score Calculation

```
risk_score = sum(weight_i * score_i for all dimensions)
overall     = 100 - risk_score (0=highest risk, 100=lowest risk)
```

Each dimension score is normalized 0-100:
- `0` = no issues in this dimension
- `100` = critical issues in this dimension

The overall score is inverted so **higher = better** (consistent with the existing compliance_score in summary_generator).

## Severity Levels

| Score Range | Label | Color |
|-------------|-------|-------|
| 80-100 | Healthy | Green |
| 60-79 | Moderate | Yellow |
| 40-59 | At Risk | Orange |
| 0-39 | Critical | Red |

## Persistence
Risk scores are stored in `risk_scores` table per org per month to enable trending.

## Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/risk/score?month=` | Current risk score with dimension breakdown |
| GET | `/risk/trend` | Risk score over time (last 6 months) |
| GET | `/risk/dimensions?month=` | Detailed dimension breakdown with transactions |
