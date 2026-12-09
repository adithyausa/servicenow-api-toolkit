"""Basic validation tests that do not require a live ServiceNow instance."""
import pytest
from src.servicenow_client import ServiceNowClient


def test_rejects_non_https_instance():
    with pytest.raises(ValueError):
        ServiceNowClient("http://example.service-now.com", "user", "password")


def test_rejects_invalid_table_name():
    client = ServiceNowClient("https://example.service-now.com", "user", "password")
    with pytest.raises(ValueError):
        client.get_records("incident;delete_all")
