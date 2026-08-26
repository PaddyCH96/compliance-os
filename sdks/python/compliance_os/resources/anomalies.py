"""Anomalies resource — anomaly detection and resolution."""

from __future__ import annotations

from typing import Any

from .._http import HttpClient


class Anomalies:
    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def list(
        self,
        *,
        severity: str | None = None,
        resolved: bool | None = None,
    ) -> list[dict[str, Any]]:
        params: dict[str, Any] = {}
        if severity:
            params["severity"] = severity
        if resolved is not None:
            params["resolved"] = str(resolved).lower()
        return self._http.get("/anomalies/", params=params)

    def resolve(self, anomaly_id: str) -> dict[str, Any]:
        return self._http.patch(f"/anomalies/{anomaly_id}/resolve")
