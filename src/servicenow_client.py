"""Minimal ServiceNow Table API client.

Keep credentials in environment variables; never hard-code them here.
"""
from __future__ import annotations

import os
from typing import Any
from urllib.parse import urlparse

import requests
from dotenv import load_dotenv


class ServiceNowClient:
    def __init__(self, instance: str, username: str, password: str, timeout: int = 20):
        parsed = urlparse(instance)
        if parsed.scheme != "https" or not parsed.netloc:
            raise ValueError("SERVICENOW_INSTANCE must be a valid HTTPS URL.")
        self.base_url = instance.rstrip("/")
        self.auth = (username, password)
        self.timeout = timeout
        self.session = requests.Session()
        self.session.auth = self.auth
        self.session.headers.update({"Accept": "application/json"})

    @classmethod
    def from_environment(cls) -> "ServiceNowClient":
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

    def get_records(
        self,
        table: str,
        query: str = "",
        fields: tuple[str, ...] = ("number", "short_description", "state"),
        limit: int = 10,
    ) -> list[dict[str, Any]]:
        """Read records from a table. Use only tables/fields you are authorized to access."""
        if not table.replace("_", "").isalnum():
            raise ValueError("Invalid table name.")
        if not 1 <= limit <= 100:
            raise ValueError("limit must be between 1 and 100.")
        url = f"{self.base_url}/api/now/table/{table}"
        response = self.session.get(
            url,
            params={
                "sysparm_query": query,
                "sysparm_fields": ",".join(fields),
                "sysparm_limit": limit,
                "sysparm_display_value": "true",
            },
            timeout=self.timeout,
        )
        response.raise_for_status()
        payload = response.json()
        return payload.get("result", [])

    def check_connection(self) -> bool:
        """Return True if a small, authorized Table API request succeeds."""
        self.get_records("incident", limit=1, fields=("number",))
        return True
