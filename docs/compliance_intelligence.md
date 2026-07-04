# Compliance Intelligence — Architecture Overview

## Purpose
Transform ComplianceOS from a workflow tool into an intelligent compliance assistant for Indian SMEs and D2C businesses.

## Architecture Layers

### Data Layer
- **Existing tables**: organizations, users, documents, transactions, anomalies, bank_statements, bank_transactions, reconciliation_results, audit_logs
- **New tables**: vendor_profiles, risk_scores, filing_readiness, forecasts, copilot_queries, explainability_chains

### Intelligence Layer
- `risk_scoring_service.py` — multi-dimensional compliance risk (0-100)
- `vendor_intelligence_service.py` — supplier reliability scoring
- `reconciliation_intelligence_service.py` — enhanced matching and detection
- `filing_readiness_service.py` — filing readiness scoring
- `forecasting_service.py` — trend projection
- `copilot_service.py` — RAG-based conversational Q&A

### API Layer (new routers)
| Router | Prefix | Purpose |
|--------|--------|---------|
| reconciliation | `/reconciliation` | Enhanced reconciliation reports (P1) |
| risk | `/risk` | Risk scoring and insights (P2) |
| vendors | `/vendors` | Supplier intelligence (P3) |
| copilot | `/copilot` | AI assistant (P4) |
| filing | `/filing-readiness` | Filing readiness (P5) |
| forecasting | `/forecasting` | Trend analysis (P6) |

### Explainability Layer (cross-cutting)
Every scoring endpoint returns:
- `reasoning_chain`: list of (rule, transaction, confidence) tuples
- `source_transactions`: IDs of transactions that triggered the score
- `rules_triggered`: rule IDs with descriptions
- `remediation_steps`: actionable items to improve score

## Tenant Isolation
All new queries filter by `org_id`. The existing `auth.org_filter` pattern is used consistently.

## Design Principles
1. Evidence-based — every score has traceable source data
2. Explainable — reasoning chains accompany all outputs
3. Incremental — works with existing data, improves over time
4. Performant — aggregation queries use indexed columns; copilot uses retrieval-augmented generation (RAG), not raw LLM generation
