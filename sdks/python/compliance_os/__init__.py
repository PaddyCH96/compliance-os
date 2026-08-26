"""ComplianceOS Python SDK — compliance intelligence for Indian SMEs."""

from __future__ import annotations

__version__ = "1.0.0"

from .client import ComplianceOS  # noqa: F401
from .exceptions import (  # noqa: F401
    AuthenticationError,
    ComplianceOSError,
    NotFoundError,
    RateLimitError,
    ScopeError,
    ValidationError,
)

__all__ = [
    "ComplianceOS",
    "ComplianceOSError",
    "AuthenticationError",
    "ScopeError",
    "RateLimitError",
    "ValidationError",
    "NotFoundError",
]
