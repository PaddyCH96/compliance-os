"""Webhooks resource — webhook subscription management."""

from __future__ import annotations

from typing import Any

from .._http import HttpClient


class Webhooks:
    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def list(self) -> list[dict[str, Any]]:
        return self._http.get("/webhooks/")

    def create(self, *, url: str, events: str) -> dict[str, Any]:
        return self._http.post(
            "/webhooks/",
            params={"url": url, "events": events},
        )

    def update(
        self,
        webhook_id: str,
        *,
        url: str | None = None,
        events: str | None = None,
        enabled: bool | None = None,
    ) -> dict[str, Any]:
        params: dict[str, Any] = {}
        if url is not None:
            params["url"] = url
        if events is not None:
            params["events"] = events
        if enabled is not None:
            params["enabled"] = str(enabled).lower()
        return self._http.put(f"/webhooks/{webhook_id}", params=params)

    def delete(self, webhook_id: str) -> dict[str, Any]:
        return self._http.delete(f"/webhooks/{webhook_id}")

    def logs(self, *, sub_id: str, limit: int = 20) -> list[dict[str, Any]]:
        return self._http.get("/webhooks/logs", params={"sub_id": sub_id, "limit": limit})
