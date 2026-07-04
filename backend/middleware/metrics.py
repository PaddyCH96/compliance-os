import json
import logging
import time
import uuid
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

logger = logging.getLogger(__name__)

TRACING_ATTR = "request_id"


class JsonLogMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        start = time.time()
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id

        response = await call_next(request)
        elapsed = time.time() - start

        log_data = {
            "request_id": request_id,
            "method": request.method,
            "path": request.url.path,
            "status": response.status_code,
            "duration_ms": round(elapsed * 1000, 2),
            "client_ip": request.client.host if request.client else None,
        }
        logger.info(json.dumps(log_data))
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Response-Time-Ms"] = str(round(elapsed * 1000, 2))

        return response


def get_request_id(request: Request) -> str:
    return getattr(request.state, TRACING_ATTR, "unknown")
