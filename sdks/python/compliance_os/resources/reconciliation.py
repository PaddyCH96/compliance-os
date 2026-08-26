"""Reconciliation resource — bank statement upload and matching."""

from __future__ import annotations

from typing import Any

from .._http import HttpClient


class Reconciliation:
    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def upload(
        self,
        *,
        file_path: str,
        month: str = "",
    ) -> dict[str, Any]:
        with open(file_path, "rb") as f:
            return self._http.upload(
                "/reconciliation/upload",
                files={"file": (file_path.split("/")[-1], f, "text/csv")},
                data={"month": month},
            )

    def list(self) -> list[dict[str, Any]]:
        return self._http.get("/reconciliation/")

    def get(self, result_id: str) -> dict[str, Any]:
        return self._http.get(f"/reconciliation/{result_id}")
