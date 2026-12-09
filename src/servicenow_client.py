"""Small ServiceNow Table API client with pagination and OAuth support.

Store credentials in environment variables or a local .env file.
Never hard-code credentials or commit the .env file.
"""
from __future__ import annotations

import os
import re
import threading
import time
from typing import Any
from urllib.parse import urlparse

import requests
from dotenv import load_dotenv


class _OAuthTokenProvider:
    """Keep an OAuth token in memory and refresh it shortly before expiry."""

    def __init__(
        self,
        token_url: str,
        client_id: str,
        client_secret: str,
        scope: str = "",
        timeout: int = 20,
        refresh_buffer: int = 60,
    ):
        self.token_url = token_url
        self.client_id = client_id
        self.client_secret = client_secret
        self.scope = scope
        self.timeout = timeout
        self.refresh_buffer = max(0, refresh_buffer)
        self._access_token: str | None = None
        self._expires_at = 0.0
        self._effective_refresh_buffer = self.refresh_buffer
        self._lock = threading.Lock()

    def get_token(self, force_refresh: bool = False) -> str:
        """Return a cached token, refreshing it when it is near expiry."""
        with self._lock:
            now = time.monotonic()
            if (
                not force_refresh
                and self._access_token
                and now < self._expires_at - self._effective_refresh_buffer
            ):
                return self._access_token

            form = {
                "grant_type": "client_credentials",
                "client_id": self.client_id,
                "client_secret": self.client_secret,
            }
            if self.scope:
                form["scope"] = self.scope

            response = requests.post(
                self.token_url,
                data=form,
                headers={"Accept": "application/json"},
                timeout=self.timeout,
            )
            response.raise_for_status()
            payload = response.json()
            token = payload.get("access_token")
            if not token:
                raise RuntimeError(
                    "ServiceNow OAuth response did not include access_token."
                )
            try:
                expires_in = int(payload.get("expires_in", 1800))
            except (TypeError, ValueError) as exc:
                raise RuntimeError(
                    "ServiceNow OAuth response included an invalid expires_in value."
                ) from exc
            if expires_in <= 0:
                raise RuntimeError(
                    "ServiceNow OAuth response included a non-positive expires_in value."
                )

            self._access_token = token
            # A short-lived token should not be considered stale immediately.
            self._effective_refresh_buffer = min(self.refresh_buffer, expires_in * 0.1)
            self._expires_at = time.monotonic() + expires_in
            return token


class ServiceNowClient:
    """Read records from a ServiceNow instance using its Table API."""

    def __init__(
        self,
        instance: str,
        username: str = "",
        password: str = "",
        timeout: int = 20,
        bearer_token: str | None = None,
        token_provider: _OAuthTokenProvider | None = None,
    ):
        parsed = urlparse(instance)
        if parsed.scheme != "https" or not parsed.netloc:
            raise ValueError("SERVICENOW_INSTANCE must be a valid HTTPS URL.")
        if not bearer_token and (not username or not password):
            raise ValueError("Provide username/password or a bearer token.")
        if timeout <= 0:
            raise ValueError("timeout must be greater than zero.")

        self.base_url = instance.rstrip("/")
        self.timeout = timeout
        self._token_provider = token_provider
        self.session = requests.Session()
        self.session.headers.update({"Accept": "application/json"})
        if bearer_token:
            self.session.headers["Authorization"] = f"Bearer {bearer_token}"
        else:
            self.session.auth = (username, password)

    @classmethod
    def from_environment(cls) -> "ServiceNowClient":
        """Build a client using basic authentication environment variables."""
        load_dotenv()
        instance = os.getenv("SERVICENOW_INSTANCE", "").strip()
        username = os.getenv("SERVICENOW_USERNAME", "").strip()
        password = os.getenv("SERVICENOW_PASSWORD", "")
        if not all((instance, username, password)):
            raise RuntimeError(
                "Set SERVICENOW_INSTANCE, SERVICENOW_USERNAME, and "
                "SERVICENOW_PASSWORD in your environment or .env file."
            )
        return cls(instance, username, password)

    @classmethod
    def from_oauth_environment(cls) -> "ServiceNowClient":
        """Build a client using cached ServiceNow OAuth client-credentials tokens.

        Tokens are kept in memory and refreshed shortly before expiry. A single
        retry with a fresh token is made if the Table API responds with HTTP 401.
        Keep the client secret on a trusted server.
        """
        load_dotenv()
        instance = os.getenv("SERVICENOW_INSTANCE", "").strip()
        client_id = os.getenv("SERVICENOW_CLIENT_ID", "").strip()
        client_secret = os.getenv("SERVICENOW_CLIENT_SECRET", "")
        scope = os.getenv("SERVICENOW_OAUTH_SCOPE", "").strip()
        if not all((instance, client_id, client_secret)):
            raise RuntimeError(
                "Set SERVICENOW_INSTANCE, SERVICENOW_CLIENT_ID, and "
                "SERVICENOW_CLIENT_SECRET to use OAuth."
            )

        parsed = urlparse(instance)
        if parsed.scheme != "https" or not parsed.netloc:
            raise ValueError("SERVICENOW_INSTANCE must be a valid HTTPS URL.")

        provider = _OAuthTokenProvider(
            token_url=f"{instance.rstrip('/')}/oauth_token.do",
            client_id=client_id,
            client_secret=client_secret,
            scope=scope,
        )
        return cls(
            instance,
            bearer_token=provider.get_token(),
            token_provider=provider,
        )

    @staticmethod
    def _validate_table(table: str) -> None:
        if not isinstance(table, str) or not re.fullmatch(r"[A-Za-z0-9_]+", table):
            raise ValueError("Invalid table name. Use letters, numbers, and underscores only.")

    @staticmethod
    def _validate_fields(fields: tuple[str, ...]) -> None:
        if not fields or any(
            not isinstance(field, str) or not re.fullmatch(r"[A-Za-z0-9_]+", field)
            for field in fields
        ):
            raise ValueError("fields must contain valid field names.")

    def get_records(
        self,
        table: str,
        query: str = "",
        fields: tuple[str, ...] = ("number", "short_description", "state"),
        limit: int = 10,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        """Read one page of records. The Table API page limit is capped at 100."""
        self._validate_table(table)
        self._validate_fields(fields)
        if not 1 <= limit <= 100:
            raise ValueError("limit must be between 1 and 100.")
        if offset < 0:
            raise ValueError("offset cannot be negative.")

        url = f"{self.base_url}/api/now/table/{table}"
        params = {
            "sysparm_query": query,
            "sysparm_fields": ",".join(fields),
            "sysparm_limit": limit,
            "sysparm_offset": offset,
            "sysparm_display_value": "true",
        }
        response = self.session.get(url, params=params, timeout=self.timeout)
        if response.status_code == 401 and self._token_provider is not None:
            token = self._token_provider.get_token(force_refresh=True)
            self.session.headers["Authorization"] = f"Bearer {token}"
            response = self.session.get(url, params=params, timeout=self.timeout)

        response.raise_for_status()
        records = response.json().get("result", [])
        if not isinstance(records, list):
            raise ValueError("Unexpected ServiceNow response: 'result' must be a list.")
        return records

    def get_all_records(
        self,
        table: str,
        query: str = "",
        fields: tuple[str, ...] = ("number", "short_description", "state"),
        page_size: int = 100,
        max_records: int = 500,
    ) -> list[dict[str, Any]]:
        """Fetch pages, stopping at max_records to bound memory and API use."""
        if not 1 <= page_size <= 100:
            raise ValueError("page_size must be between 1 and 100.")
        if max_records < 1:
            raise ValueError("max_records must be at least 1.")

        records: list[dict[str, Any]] = []
        while len(records) < max_records:
            current_limit = min(page_size, max_records - len(records))
            page = self.get_records(
                table=table,
                query=query,
                fields=fields,
                limit=current_limit,
                offset=len(records),
            )
            records.extend(page[:current_limit])
            if len(page) < current_limit:
                break
        return records

    def check_connection(self) -> bool:
        """Return True if a small, authorized Table API request succeeds."""
        self.get_records("incident", limit=1, fields=("number",))
        return True
