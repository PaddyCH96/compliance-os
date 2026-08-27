import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, APIRouter, Depends
from fastapi.middleware.cors import CORSMiddleware

import database
import models
import config
from routers import upload, transactions, anomalies, documents, reconciliation, auth as auth_router
import auth
from routers import risk, vendors, reconciliation_reports, copilot, filing_readiness, forecasting, explainability
from routers import workflows, notifications, erp_integrations, filing_operations, audit_events, executive_reporting
from routers import api_keys, webhooks, marketplace, custom_rules, partner_portal, benchmarking
from middleware.security import SecurityHeadersMiddleware, RateLimitMiddleware
from middleware.metrics import JsonLogMiddleware
from middleware.redirect import LegacyRedirectMiddleware
from sandbox import reset_sandbox, seed_sandbox

logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

_start_time = time.time()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting ComplianceOS API v3.0 (env=%s)", config.ENVIRONMENT)
    config.validate_config()
    models.Base.metadata.create_all(bind=database.engine)
    logger.info("Database tables verified")
    from job_processor import start_worker
    start_worker()
    yield
    logger.info("Shutting down ComplianceOS API")


app = FastAPI(
    title="ComplianceOS API",
    version="3.0.0",
    description="ComplianceOS Public API — compliance intelligence, invoice processing, and risk scoring. All endpoints available under /v1/ prefix.",
    lifespan=lifespan,
    docs_url="/docs",
    openapi_tags=[
        {"name": "auth", "description": "User authentication and registration"},
        {"name": "transactions", "description": "Invoice transactions and summaries"},
        {"name": "risk", "description": "Risk scoring and trending"},
        {"name": "documents", "description": "Document management"},
        {"name": "upload", "description": "File upload and processing"},
        {"name": "api-keys", "description": "API key management"},
        {"name": "webhooks", "description": "Webhook subscriptions"},
    ],
)

cors_origins = ["*"] if config.CORS_ORIGINS == "*" else config.CORS_ORIGINS.split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=cors_origins != ["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(JsonLogMiddleware)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(LegacyRedirectMiddleware)
app.add_middleware(
    RateLimitMiddleware,
    requests_per_window=config.RATE_LIMIT_REQUESTS,
    window_seconds=config.RATE_LIMIT_WINDOW,
)

v1_router = APIRouter(prefix="/v1")

app.include_router(auth_router.router)
app.include_router(upload.router)
app.include_router(transactions.router)
app.include_router(anomalies.router)
app.include_router(documents.router)
app.include_router(reconciliation.router)
app.include_router(risk.router)
app.include_router(vendors.router)
app.include_router(reconciliation_reports.router)
app.include_router(copilot.router)
app.include_router(filing_readiness.router)
app.include_router(forecasting.router)
app.include_router(explainability.router)
app.include_router(workflows.router)
app.include_router(notifications.router)
app.include_router(erp_integrations.router)
app.include_router(filing_operations.router)
app.include_router(audit_events.router)
app.include_router(executive_reporting.router)
app.include_router(api_keys.router)
app.include_router(webhooks.router)
app.include_router(marketplace.router)
app.include_router(custom_rules.router)
app.include_router(partner_portal.router)
app.include_router(benchmarking.router)

v1_router.include_router(auth_router.router)
v1_router.include_router(upload.router)
v1_router.include_router(transactions.router)
v1_router.include_router(anomalies.router)
v1_router.include_router(documents.router)
v1_router.include_router(reconciliation.router)
v1_router.include_router(risk.router)
v1_router.include_router(vendors.router)
v1_router.include_router(reconciliation_reports.router)
v1_router.include_router(copilot.router)
v1_router.include_router(filing_readiness.router)
v1_router.include_router(forecasting.router)
v1_router.include_router(explainability.router)
v1_router.include_router(workflows.router)
v1_router.include_router(notifications.router)
v1_router.include_router(erp_integrations.router)
v1_router.include_router(filing_operations.router)
v1_router.include_router(audit_events.router)
v1_router.include_router(executive_reporting.router)
v1_router.include_router(api_keys.router)
v1_router.include_router(webhooks.router)
v1_router.include_router(marketplace.router)
v1_router.include_router(custom_rules.router)
v1_router.include_router(partner_portal.router)
v1_router.include_router(benchmarking.router)

app.include_router(v1_router)


@app.get("/")
def read_root():
    return {"message": "Welcome to ComplianceOS API", "version": "3.0.0", "docs": "/docs"}


@app.get("/health")
def health_check():
    db_ok = True
    try:
        with database.SessionLocal() as db:
            db.execute(database.Base.metadata.tables["organizations"].select().limit(1))
    except Exception as e:
        logger.error("Health check DB failure: %s", str(e))
        db_ok = False

    return {
        "status": "healthy" if db_ok else "degraded",
        "version": "3.0.0",
        "database": "connected" if db_ok else "disconnected",
        "uptime_seconds": round(time.time() - _start_time, 1),
    }


@app.get("/health/ready")
def readiness():
    try:
        with database.SessionLocal() as db:
            db.execute(database.Base.metadata.tables["organizations"].select().limit(1))
        return {"status": "ready"}
    except Exception:
        from fastapi.responses import JSONResponse
        return JSONResponse(status_code=503, content={"status": "not ready"})


@app.get("/health/live")
def liveness():
    return {"status": "alive"}


sandbox_router = APIRouter(prefix="/sandbox", tags=["sandbox"])


@sandbox_router.post("/reset")
def sandbox_reset(
    db: database.SessionLocal = Depends(database.get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    if not config.SANDBOX_MODE:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Sandbox not available")
    if current_user.role != models.UserRole.ADMIN:
        from fastapi import HTTPException
        raise HTTPException(status_code=403, detail="Admin only")
    reset_sandbox(db)
    result = seed_sandbox(db)
    return {"status": "reset", **result}


app.include_router(sandbox_router)
