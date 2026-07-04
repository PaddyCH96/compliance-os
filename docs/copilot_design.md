# AI Compliance Copilot

## Architecture

The copilot uses retrieval-augmented generation (RAG):
1. Parse natural language query → extract intent and parameters
2. Query the database for relevant data (transactions, anomalies, risk scores)
3. Format results with citations
4. Return structured response with evidence

No raw LLM generation on customer data. All responses cite specific transactions, anomalies, or documents.

## Query Classification

| Intent | Example | Data Source |
|--------|---------|-------------|
| score_explanation | "Why did my score drop?" | RiskScore, Anomaly |
| gst_mismatch | "Show invoices with GST issues" | Transaction, Anomaly |
| vendor_risk | "Which vendors are risky?" | VendorProfile, Anomaly |
| filing_actions | "What to do before filing?" | FilingReadiness, Anomaly |
| reconciliation | "Are my books reconciled?" | ReconciliationResult, BankTransaction |
| forecasting | "What will my GST be next month?" | Forecast |
| trend | "How is my compliance trending?" | RiskScore (historical) |

## Response Format

```json
{
  "answer": "Your compliance score dropped 15 points due to 3 unreconciled transactions...",
  "confidence": 0.92,
  "sources": [
    {"type": "transaction", "id": "tx-123", "description": "Missing bank match for INV-001"},
    {"type": "anomaly", "id": "anom-456", "rule": "RULE_GST_MISMATCH"}
  ],
  "actions": [
    "Upload bank statement for March to reconcile 3 unmatched transactions",
    "Resolve 2 GST mismatch anomalies on INV-002 and INV-003"
  ]
}
```

## Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/copilot/ask` | Ask a compliance question |
| GET | `/copilot/suggestions` | Get suggested questions based on current state |
