"""Authentication helpers for the ComplianceOS Python SDK."""

from __future__ import annotations


class ApiKeyAuth:
    """Simple container for API key credentials.

    The actual header injection is handled by ``HttpClient`` — this
    exists so the public surface mirrors typical auth-module patterns
    and can be extended later (e.g. OAuth2 bearer tokens).
    """

    def __init__(self, api_key: str) -> None:
        if not api_key:
            raise ValueError("api_key must not be empty")
        self.api_key = api_key

    def __repr__(self) -> str:
        masked = self.api_key[:4] + "****" + self.api_key[-4:] if len(self.api_key) > 8 else "****"
        return f"ApiKeyAuth(api_key={masked!r})"
