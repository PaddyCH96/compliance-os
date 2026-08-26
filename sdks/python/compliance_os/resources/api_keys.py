"""API keys resource — API key lifecycle management."""

from __future__ import annotations

from typing import Any

from .._http import HttpClient


class ApiKeys:
    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def create(
        self,
        *,
        name: str,
        scopes: str = "read",
        rate_limit: int = 60,
    ) -> dict[str, Any]:
        return self._http.post(
            "/api-keys/",
            params={"name": name, "scopes": scopes, "rate_limit": rate_limit},
        )

    def list(self) -> list[dict[str, Any]]:
        return self._http.get("/api-keys/")

    def revoke(self, key_id: str) -> dict[str, Any]:
        return self._http.delete(f"/api-keys/{key_id}")

    def usage(self) -> dict[str, Any]:
        return self._http.get("/api-keys/usage")
