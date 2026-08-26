"""Vendors resource — vendor intelligence and profiling."""

from __future__ import annotations

from typing import Any

from .._http import HttpClient


class Vendors:
    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def list(self) -> list[dict[str, Any]]:
        return self._http.get("/vendors/")

    def top(self, *, limit: int = 10) -> list[dict[str, Any]]:
        return self._http.get("/vendors/top", params={"limit": limit})

    def risky(self, *, limit: int = 10) -> list[dict[str, Any]]:
        return self._http.get("/vendors/risky", params={"limit": limit})

    def trend(self, vendor_name: str, *, months: int = 6) -> list[dict[str, Any]]:
        return self._http.get(
            f"/vendors/{vendor_name}/trend",
            params={"months": months},
        )
