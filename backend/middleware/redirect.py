from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import RedirectResponse


KNOWN_PREFIXES = {
    "transactions", "upload", "anomalies", "documents", "reconciliation",
    "risk", "vendors", "reconciliation-reports", "copilot", "filing-readiness",
    "forecasting", "explainability", "workflows", "notifications",
    "erp-integrations", "filing-operations", "audit-events",
    "executive-reporting", "api-keys", "webhooks", "marketplace",
    "custom-rules", "partner-portal", "benchmarking", "auth",
}


class LegacyRedirectMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        path = request.url.path

        if path.startswith("/v1/") or path.startswith("/health") or path == "/":
            return await call_next(request)

        if path.startswith("/docs") or path.startswith("/openapi.json") or path.startswith("/redoc") or path.startswith("/favicon.ico"):
            return await call_next(request)

        first_segment = path.strip("/").split("/")[0] if path.strip("/") else ""

        if first_segment in KNOWN_PREFIXES:
            return RedirectResponse(url="/v1" + path, status_code=301)

        return await call_next(request)
