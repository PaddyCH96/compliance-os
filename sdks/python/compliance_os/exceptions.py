"""Exception hierarchy for the ComplianceOS Python SDK."""

from __future__ import annotations


class ComplianceOSError(Exception):
    """Base exception for all ComplianceOS API errors."""

    def __init__(self, message: str, *, status_code: int | None = None, response_body: dict | None = None) -> None:
        self.message = message
        self.status_code = status_code
        self.response_body = response_body
        super().__init__(self.message)


class AuthenticationError(ComplianceOSError):
    """Raised when API key is invalid or missing (401)."""


class ScopeError(ComplianceOSError):
    """Raised when the API key lacks the required scope (403)."""


class RateLimitError(ComplianceOSError):
    """Raised when the rate limit is exceeded (429)."""


class ValidationError(ComplianceOSError):
    """Raised when request data fails validation (400)."""


class NotFoundError(ComplianceOSError):
    """Raised when a resource is not found (404)."""
