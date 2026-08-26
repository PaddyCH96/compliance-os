import os
import logging

logger = logging.getLogger(__name__)

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:password@localhost:5432/compliance_os")

SECRET_KEY = os.getenv("SECRET_KEY", "change-me-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OUR_GSTIN = os.getenv("OUR_GSTIN", "27AAAAA0000A1Z5")

MAX_FILE_SIZE = 10 * 1024 * 1024
ALLOWED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".csv", ".txt"}
ALLOWED_MIME_TYPES = {
    "application/pdf",
    "image/png", "image/jpeg",
    "text/csv", "text/plain",
}
UPLOAD_DIR = "uploads"

ENVIRONMENT = os.getenv("ENVIRONMENT", "development")
SANDBOX_MODE = ENVIRONMENT == "sandbox"
SANDBOX_DB_URL = os.getenv("SANDBOX_DB_URL", "sqlite:///sandbox.db")
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "*")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
WORKERS = int(os.getenv("WORKERS", "4"))

RATE_LIMIT_ENABLED = os.getenv("RATE_LIMIT_ENABLED", "false").lower() == "true"
RATE_LIMIT_REQUESTS = int(os.getenv("RATE_LIMIT_REQUESTS", "100"))
RATE_LIMIT_WINDOW = int(os.getenv("RATE_LIMIT_WINDOW", "60"))

REDIS_URL = os.getenv("REDIS_URL", "")
SENTRY_DSN = os.getenv("SENTRY_DSN", "")

REQUIRED_IN_PRODUCTION = ["SECRET_KEY"]


def validate_config():
    if ENVIRONMENT == "production":
        missing = []
        for var in REQUIRED_IN_PRODUCTION:
            val = globals().get(var) or os.getenv(var)
            if not val or val == "change-me-in-production":
                missing.append(var)
        if missing:
            msg = f"Missing or invalid required env vars in production: {missing}"
            logger.error(msg)
            raise SystemExit(msg)
        if CORS_ORIGINS == "*":
            logger.warning("CORS_ORIGINS is set to '*' in production — restrict to specific origins")


ALLOWED_EXTENSIONS_MAP = {
    ".pdf": "application/pdf",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".csv": "text/csv",
    ".txt": "text/plain",
}
