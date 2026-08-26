"""Documents resource — document management and retrieval."""

from __future__ import annotations

from typing import Any

from .._http import HttpClient


class Documents:
    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def list(
        self,
        *,
        skip: int = 0,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        return self._http.get("/documents/", params={"skip": skip, "limit": limit})

    def get(self, document_id: str) -> dict[str, Any]:
        return self._http.get(f"/documents/{document_id}")
