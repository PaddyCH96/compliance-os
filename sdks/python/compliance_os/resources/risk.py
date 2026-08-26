"""Risk resource — risk scoring and trending."""

from __future__ import annotations

from typing import Any

from .._http import HttpClient


class Risk:
    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def score(self, *, month: str) -> dict[str, Any]:
        return self._http.get("/risk/score", params={"month": month})

    def trend(self, *, months: int = 6) -> list[dict[str, Any]]:
        return self._http.get("/risk/trend", params={"months": months})

    def dimensions(self, *, month: str) -> dict[str, Any]:
        return self._http.get("/risk/dimensions", params={"month": month})
