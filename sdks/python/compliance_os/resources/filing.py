"""Filing resource — GSTR filing package operations."""

from __future__ import annotations

from typing import Any

from .._http import HttpClient


class Filing:
    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def list_packages(self) -> list[dict[str, Any]]:
        return self._http.get("/filing/packages")

    def create_package(self, *, month: str) -> dict[str, Any]:
        return self._http.post("/filing/packages", params={"month": month})

    def get_package(self, package_id: str) -> dict[str, Any]:
        return self._http.get(f"/filing/packages/{package_id}")

    def submit(self, package_id: str) -> dict[str, Any]:
        return self._http.post(f"/filing/packages/{package_id}/submit")

    def approve(
        self,
        package_id: str,
        *,
        approve: bool,
        comments: str | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {"approve": approve}
        if comments is not None:
            payload["comments"] = comments
        return self._http.post(f"/filing/packages/{package_id}/approve", json=payload)

    def export(
        self,
        package_id: str,
        *,
        format: str = "json",
    ) -> Any:
        return self._http.get(
            f"/filing/packages/{package_id}/export",
            params={"format": format},
        )
