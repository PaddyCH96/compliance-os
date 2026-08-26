"""HTTP client with retry logic for the ComplianceOS Python SDK."""

from __future__ import annotations

import time
from typing import Any

import httpx

from .exceptions import (
    AuthenticationError,
    ComplianceOSError,
    NotFoundError,
    RateLimitError,
    ScopeError,
    ValidationError,
)

_MAX_RETRIES = 3
_BASE_BACKOFF = 1.0


class HttpClient:
    """Low-level HTTP client wrapping httpx with retry on 429."""

    def __init__(
        self,
        base_url: str,
        api_key: str,
        timeout: float = 30.0,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._client = httpx.Client(
            base_url=self._base_url,
            headers={
                "X-API-Key": api_key,
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            timeout=timeout,
        )

    def get(self, path: str, *, params: dict[str, Any] | None = None) -> Any:
        return self._request("GET", path, params=params)

    def post(
        self,
        path: str,
        *,
        json: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
    ) -> Any:
        return self._request("POST", path, json=json, params=params)

    def put(
        self,
        path: str,
        *,
        json: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
    ) -> Any:
        return self._request("PUT", path, json=json, params=params)

    def patch(
        self,
        path: str,
        *,
        json: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
    ) -> Any:
        return self._request("PATCH", path, json=json, params=params)

    def delete(self, path: str, *, params: dict[str, Any] | None = None) -> Any:
        return self._request("DELETE", path, params=params)

    def upload(
        self,
        path: str,
        *,
        files: dict[str, Any],
        data: dict[str, Any] | None = None,
    ) -> Any:
        headers = {"X-API-Key": self._client.headers["X-API-Key"]}
        with httpx.Client(
            base_url=self._base_url,
            headers=headers,
            timeout=self._client.timeout,
        ) as tmp:
            resp = tmp.post(path, files=files, data=data or {})
            return self._handle_response(resp)

    def close(self) -> None:
        self._client.close()

    def _request(
        self,
        method: str,
        path: str,
        *,
        json: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
    ) -> Any:
        last_exc: Exception | None = None

        for attempt in range(_MAX_RETRIES):
            try:
                resp = self._client.request(method, path, json=json, params=params)
                return self._handle_response(resp)
            except RateLimitError as exc:
                last_exc = exc
                if attempt < _MAX_RETRIES - 1:
                    retry_after = _BASE_BACKOFF * (2 ** attempt)
                    time.sleep(retry_after)
                    continue
                raise
            except ComplianceOSError:
                raise
            except httpx.TimeoutException as exc:
                raise ComplianceOSError(f"Request timed out: {exc}") from exc
            except httpx.HTTPError as exc:
                raise ComplianceOSError(f"HTTP error: {exc}") from exc

        raise last_exc  # type: ignore[misc]

    @staticmethod
    def _handle_response(resp: httpx.Response) -> Any:
        status = resp.status_code

        if 200 <= status < 300:
            if status == 204 or not resp.content:
                return None
            return resp.json()

        try:
            body = resp.json()
        except Exception:
            body = {"message": resp.text or "Unknown error"}

        message = body.get("message") or body.get("detail") or "Unknown error"

        if status == 401:
            raise AuthenticationError(message, status_code=status, response_body=body)
        if status == 403:
            raise ScopeError(message, status_code=status, response_body=body)
        if status == 404:
            raise NotFoundError(message, status_code=status, response_body=body)
        if status == 429:
            raise RateLimitError(message, status_code=status, response_body=body)
        if 400 <= status < 500:
            raise ValidationError(message, status_code=status, response_body=body)
        if status >= 500:
            raise ComplianceOSError(message, status_code=status, response_body=body)

        raise ComplianceOSError(
            f"Unexpected status {status}: {message}",
            status_code=status,
            response_body=body,
        )
