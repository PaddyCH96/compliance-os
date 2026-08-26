"""Transactions resource — invoice transactions and summaries."""

from __future__ import annotations

from typing import Any

from .._http import HttpClient


class Transactions:
    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def list(
        self,
        *,
        skip: int = 0,
        limit: int = 100,
        month: str | None = None,
    ) -> list[dict[str, Any]]:
        params: dict[str, Any] = {"skip": skip, "limit": limit}
        if month:
            params["month"] = month
        return self._http.get("/transactions/", params=params)

    def summary(self, *, month: str) -> dict[str, Any]:
        return self._http.get("/transactions/summary", params={"month": month})

    def export(
        self,
        *,
        month: str,
        format: str = "json",
    ) -> Any:
        return self._http.get(
            "/transactions/export",
            params={"month": month, "format": format},
        )
