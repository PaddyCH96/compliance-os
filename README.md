# ComplianceOS

AI-powered GST compliance platform for Indian SMEs and D2C sellers. Automates invoice ingestion, anomaly detection, bank reconciliation, risk scoring, workflow management, and partner ecosystem operations.

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                   Nginx (port 80)                        │
│            /api/* → backend:8000  / → frontend:3000    │
└─────────────────────────────────────────────────────────┘
         │                                    │
┌────────▼──────────┐           ┌────────────▼──────────┐
│  FastAPI Backend   │           │  Next.js 16 Frontend  │
│  (port 8000)       │           │  (port 3000)           │
│                    │           │                        │
│  routers/          │           │  app/                  │
│  services/         │           │  page.tsx (dashboard)  │
│  middleware/       │           └────────────────────────┘
│  models.py         │
└────────┬───────────┘
         │
┌────────▼───────────┐
│   PostgreSQL 15     │
│   (Alembic-ready)   │
└────────────────────┘
```

**Key subsystems:**
- **Auth** — JWT-based, multi-tenant (org-scoped), 3 roles (admin/accountant/viewer)
- **Ingestion** — File upload → magic byte validation → OCR (Tesseract) → LLM extraction (OpenAI or mock fallback) → classification → anomaly detection
- **Compliance Intelligence** — Risk scoring (7 dimensions, 0-100), vendor profiling, filing readiness, forecasting, explainability, copilot
- **Operations Platform** — Workflow engine (state machine + SLA), notifications (SMTP), ERP connectors, filing operations, audit events with SHA-256 tamper detection, executive dashboards
- **Ecosystem** — API key management (SHA-256 hashed), webhooks (HMAC signed), marketplace app connectors, custom rules engine (JSON conditions), partner portal, industry benchmarking (anonymized)

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.10+ (FastAPI, SQLAlchemy, Pydantic V2) |
| Database | PostgreSQL 15 (primary) / SQLite (test/dev) |
| Frontend | Next.js 16 (App Router), React 19, TypeScript 5 |
| AI/OCR | Tesseract OCR (PyMuPDF), OpenAI GPT extraction |
| Infra | Docker Compose (Postgres + Backend + Frontend + Nginx) |

## Quick Start

### Prerequisites
- Python 3.10+, Node.js 20+
- Docker (optional, for PostgreSQL)

### 1. Backend
```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # edit if needed
uvicorn main:app --reload --port 8000
```

### 2. Frontend
```bash
cd frontend
npm install
npm run dev
```

### 3. Database
```bash
# Option A: Local SQLite (automatic, no setup)
# Option B: PostgreSQL via Docker
docker compose up db -d
```

### 4. Test
```bash
cd backend && python -m pytest test_main.py -v
```

## API Overview

The API serves at `http://localhost:8000` with docs at `/docs`:

| Prefix | Module | Auth |
|--------|--------|------|
| `/auth` | Registration, login, profile | Public (register/login) |
| `/upload/` | Invoice upload (sync + async) | Required |
| `/documents/` | Document listing/details | Required |
| `/transactions/` | Transactions, summary, export | Required |
| `/anomalies/` | Anomaly flags, resolve | Required |
| `/reconciliation` | Bank statement upload, matching | Required |
| `/risk` | Compliance risk score (7-dimension) | Required |
| `/vendors` | Vendor intelligence profiles | Required |
| `/copilot` | Natural language compliance queries | Required |
| `/filing-readiness` | Filing prep + checklist | Required |
| `/forecasting` | Revenue/tax forecasts | Required |
| `/explain` | Score reasoning chains | Required |
| `/dashboard` | Executive posture/trends/workload | Required |
| `/workflows` | Workflow instances + definitions | Required |
| `/notifications` | SMTP/Slack notification configs | Required |
| `/erp` | ERP sync configs + logs | Required |
| `/filing-operations` | Filing packages + approvals | Required |
| `/audit-events` | Audit trail with tamper detection | Required |
| `/api-keys` | API key management | Admin |
| `/webhooks` | Webhook subscriptions + logs | Admin |
| `/marketplace` | App marketplace (Shopify, WooCommerce, etc.) | Required |
| `/custom-rules` | Custom anomaly rules (8 operators) | Required |
| `/partner` | Partner portal + client management | Admin |
| `/benchmarking` | Industry benchmark comparison | Required |

## Running with Docker

### Development
```bash
docker compose up --build
```

### Production
```bash
ENVIRONMENT=production \
  SECRET_KEY=$(openssl rand -hex 32) \
  CORS_ORIGINS=https://app.example.com \
  docker compose --profile production up --build -d
```

## Testing

```bash
cd backend
python -m pytest test_main.py -v

cd frontend
npm run lint
```

## Security

- JWT authentication on all endpoints (except register/login)
- Password hashing with SHA-256 salt
- Magic byte file validation (prevents MIME type spoofing)
- Content hash deduplication (409 on re-upload)
- Rate limiting (configurable, sliding window)
- Security headers: HSTS, X-Frame-Options, nosniff, XSS-Protection
- SHA-256 tamper detection on audit events

## Key Documents

- `docs/deployment.md` — Docker, env vars, backup/restore
- `docs/operations.md` — Health checks, logging, troubleshooting
- `test_report.md` — Test results and coverage
- `security_audit.md` — Security review findings
- `docs/*.md` — Design docs for phases 4-6
