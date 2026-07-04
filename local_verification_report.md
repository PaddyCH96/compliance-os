# Local Verification Report — ComplianceOS

**Generated**: 2026-07-04
**Environment**: macOS (Apple Silicon) + Docker Desktop

---

## Services Status

| Service | Container Name | Port (Host:Container) | Status |
|---------|---------------|----------------------|--------|
| PostgreSQL 15 | `compliance-os-db-1` | `5433:5432` | ✅ Healthy |
| Backend API | `compliance-os-backend-1` | `8001:8000` | ✅ Healthy |
| Frontend | `compliance-os-frontend-1` | `3006:3000` | ✅ Healthy |

---

## Access URLs

| Resource | URL |
|----------|-----|
| **Frontend** | http://localhost:3006 |
| **Backend API** | http://localhost:8001 |
| **API Docs (Swagger)** | http://localhost:8001/docs |
| **Health Check** | http://localhost:8001/health/live |

---

## Test Credentials

| Role | Email | Password |
|------|-------|----------|
| Admin | `admin@complianceos.local` | `admin123!` |

**Organization**: ComplianceOS Demo Corp (GSTIN: 27AAAAA0000A1Z5)

---

## Test Dataset

All test files are in `test_data/` at the project root.

### Invoice Files (10)

| File | Description |
|------|-------------|
| `invoice_example.txt` | Standard B2B expense invoice (already ingested) |
| `invoice_b2b_expense.txt` | B2B purchase with GST |
| `invoice_b2c_sale.txt` | B2C retail sale |
| `invoice_duplicate.txt` | Duplicate of b2b_expense (for dedup testing) |
| `invoice_gst_mismatch.txt` | Wrong GST rate (1000 base + 500 GST = 18% shoould be 180) |
| `invoice_no_gstin.txt` | Missing supplier GSTIN |
| `invoice_spike.txt` | High-value transaction spike detection |
| `invoice_sale_7.txt` through `invoice_sale_10.txt` | Batch B2C sales |

### CSV Files

| File | Description |
|------|-------------|
| `bank_statement.csv` | Sample bank statement for reconciliation |

---

## Seed Script

```bash
python3 scripts/seed_docker.py
```

Idempotent — handles already-registered users and duplicate files gracefully.

---

## Seeded Data Summary

- **12** transactions processed
- **7** anomalies detected
- Total sales: **₹606,805.00**
- Net payable GST: **₹91,387.96**
- Compliance score: **0** (requires GSTR filing to improve)

---

## Smoke Test Results

| Test | Endpoint | Result |
|------|----------|--------|
| Health (liveness) | `GET /health/live` | ✅ `{"status":"alive"}` |
| Health (readiness) | `GET /health/ready` | ✅ `{"status":"ready"}` |
| User Registration | `POST /auth/register` | ✅ Token returned |
| User Login | `POST /auth/login` | ✅ Token returned |
| Auth Profile | `GET /auth/me` | ✅ Admin user with org |
| File Upload | `POST /upload/` | ✅ Document + transaction extracted |
| Transactions List | `GET /transactions/` | ✅ 12 transactions |
| Monthly Summary | `GET /transactions/summary` | ✅ Full summary |
| Anomalies List | `GET /anomalies/` | ✅ 7 anomalies |
| Export | `GET /transactions/export` | ✅ JSON export |
| API Docs | `GET /docs` | ✅ HTTP 200 |
| Frontend | `GET /` | ✅ HTTP 200 |

---

## Changes Made During Setup

| File | Change |
|------|--------|
| `docker-compose.yml` | Removed port bindings from base config → moved to override |
| `docker-compose.override.yml` | **Created** — maps ports 5433/8001/3006 |
| `backend/Dockerfile` | Fixed `pip install` to system-wide (`/usr/local`) instead of `--user` to avoid permission errors for `compliance` user |
| `docker-compose.yml` (backend healthcheck) | Changed from `wget` to `python3 -c urllib.request` (wget not in slim image) |
| `backend/.env` | **Created** from `.env.example` |
| `frontend/.env` | **Created** from `.env.example` with port 8001 |
| `frontend/.env.example` | Updated default API base to port 8001 |
| `scripts/seed_docker.py` | **Created** — auth-aware seed script with register/login/upload |

---

## Known Issues

1. **Compliance score is 0** — This is expected; score improves after GSTR filing operations are run. Manual filing via the `/filing/` endpoints may be needed.
2. **OCR pipeline requires real PDF/image** — Text-based `*.txt` files use mock extraction; real OCR is triggered only for PDF/image uploads with embedded scans.
3. **No background job processing for async uploads** — The async upload pipeline (`POST /upload/async`) requires a running worker; the current single-worker mode uses sync processing.
4. **Port conflicts with other Docker projects** — FocusFlow uses 5432/8000, Open WebUI uses 3000. ComplianceOS remapped to 5433/8001/3006.

---

## Manual QA Checklist

### Backend

- [ ] Visit http://localhost:8001/docs — Swagger UI loads
- [ ] Try `POST /auth/login` with test credentials → returns token
- [ ] Try `GET /transactions/` with auth → returns 12 transactions
- [ ] Try `GET /transactions/summary?month=2023-10` → returns financial summary
- [ ] Try `GET /anomalies/` → returns 7 detected anomalies
- [ ] Try `POST /upload/` with a new file from `test_data/`
- [ ] Try `GET /transactions/export?month=2023-10&format=csv`

### Frontend

- [ ] Visit http://localhost:3006 — Dashboard loads
- [ ] KPI cards display financial metrics
- [ ] Upload area accepts file drops
- [ ] Compliance score gauge renders
- [ ] Transaction table populates
- [ ] Anomaly cards render
- [ ] Activity feed displays
- [ ] Copilot panel opens/closes
- [ ] Sidebar navigation switches views (dashboard/transactions/anomalies/documents/reports/settings/help)

### Data Integrity

- [ ] Upload 2 duplicate files → second should be rejected (409)
- [ ] Upload `invoice_duplicate.txt` → should be detected as duplicate content
- [ ] Upload `invoice_gst_mismatch.txt` → anomaly generated for rate mismatch
- [ ] Upload `invoice_no_gstin.txt` → anomaly generated for missing GSTIN

---

## Docker Commands

```bash
# Start
cd /Users/paddykadamuthuri/projects/compliance-os
docker compose up -d --wait

# Stop
docker compose down

# View logs
docker compose logs -f backend
docker compose logs -f frontend
docker compose logs -f db

# Rebuild (after Dockerfile changes)
docker compose build --no-cache backend

# Full reset (destroys data)
docker compose down -v
docker compose up -d --wait
python3 scripts/seed_docker.py
```

---

## Summary

✅ **All verification criteria met**
- Docker containers build and run successfully
- Application is reachable at http://localhost:3006
- Backend API responds successfully at http://localhost:8001
- All 12 smoke tests pass
- Test data seeded with 12 transactions, 7 anomalies, and a test admin user
- Local testing can begin immediately
