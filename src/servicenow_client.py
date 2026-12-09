"""Small ServiceNow Table API client with pagination and OAuth support.

Store credentials in environment variables or a local .env file.
Never hard-code credentials or commit the .env file.
"""
from __future__ import annotations

import os
import re
from typing import Any
from urllib.parse import urlparse

import requests
from dotenv import load_dotenv


class ServiceNowClient:
    """Read records from a ServiceNow instance using its Table API."""

    def __init__(
        self,
        instance: str,
        username: str = "",
        password: str = "",
        timeout: int = 20,
        bearer_token: str | None = None,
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
        """Get a ServiceNow OAuth client-credentials token and create a bearer client.

        The ServiceNow instance must have a client application configured for
        the client-credentials grant. Keep the client secret on a trusted server.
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

        form = {
            "grant_type": "client_credentials",
            "client_id": client_id,
            "client_secret": client_secret,
        }
        if scope:
            form["scope"] = scope

        response = requests.post(
            f"{instance.rstrip('/')}/oauth_token.do",
            data=form,
            headers={"Accept": "application/json"},
            timeout=20,
        )
        response.raise_for_status()
        payload = response.json()
        token = payload.get("access_token")
        if not token:
            raise RuntimeError("ServiceNow OAuth response did not include access_token.")
        return cls(instance, bearer_token=token)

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

        response = self.session.get(
            f"{self.base_url}/api/now/table/{table}",
            params={
                "sysparm_query": query,
                "sysparm_fields": ",".join(fields),
                "sysparm_limit": limit,
                "sysparm_offset": offset,
                "sysparm_display_value": "true",
            },
            timeout=self.timeout,
        )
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
