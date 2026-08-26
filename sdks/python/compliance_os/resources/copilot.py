"""Copilot resource — AI-powered compliance assistant."""

from __future__ import annotations

from typing import Any

from .._http import HttpClient


class Copilot:
    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def ask(self, query: str) -> dict[str, Any]:
        return self._http.post("/copilot/ask", json={"query": query})

    def suggestions(self) -> dict[str, Any]:
        return self._http.get("/copilot/suggestions")
