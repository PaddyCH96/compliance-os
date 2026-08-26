"""ComplianceOS Python SDK — main client entry point."""

from __future__ import annotations

from ._http import HttpClient
from .resources import (
    Anomalies,
    ApiKeys,
    Copilot,
    Documents,
    Filing,
    Reconciliation,
    Risk,
    Transactions,
    Vendors,
    Webhooks,
)

_DEFAULT_BASE_URL = "http://localhost:8000"


class ComplianceOS:
    """ComplianceOS API client.

    Usage::

        from compliance_os import ComplianceOS

        client = ComplianceOS(api_key="your-key")
        transactions = client.transactions.list(month="2024-06")
    """

    def __init__(
        self,
        api_key: str,
        *,
        base_url: str = _DEFAULT_BASE_URL,
        timeout: float = 30.0,
    ) -> None:
        self._http = HttpClient(base_url=base_url, api_key=api_key, timeout=timeout)

        self.transactions = Transactions(self._http)
        self.documents = Documents(self._http)
        self.risk = Risk(self._http)
        self.anomalies = Anomalies(self._http)
        self.copilot = Copilot(self._http)
        self.filing = Filing(self._http)
        self.webhooks = Webhooks(self._http)
        self.vendors = Vendors(self._http)
        self.reconciliation = Reconciliation(self._http)
        self.api_keys = ApiKeys(self._http)

    def health(self) -> dict:
        """Check the API health status."""
        return self._http.get("/health")

    def close(self) -> None:
        """Close the underlying HTTP client."""
        self._http.close()

    def __enter__(self) -> "ComplianceOS":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
