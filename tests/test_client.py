"""Unit tests for the ServiceNow client; no live instance is required."""
from unittest.mock import Mock, patch

import pytest
import requests

from src.servicenow_client import ServiceNowClient, _OAuthTokenProvider


@pytest.fixture
def client():
    return ServiceNowClient("https://example.service-now.com", "user", "password")


def response_with(records, status_code=200):
    response = Mock()
    response.status_code = status_code
    response.json.return_value = {"result": records}
    response.raise_for_status.return_value = None
    return response


def token_response(token, expires_in=1800):
    response = Mock()
    response.json.return_value = {"access_token": token, "expires_in": expires_in}
    response.raise_for_status.return_value = None
    return response


def test_rejects_non_https_instance():
    with pytest.raises(ValueError):
        ServiceNowClient("http://example.service-now.com", "user", "password")


def test_rejects_missing_credentials():
    with pytest.raises(ValueError):
        ServiceNowClient("https://example.service-now.com", "", "password")


@pytest.mark.parametrize("table", ["incident;delete_all", "incident/path", ""])
def test_rejects_invalid_table_name(client, table):
    with pytest.raises(ValueError):
        client.get_records(table)


def test_rejects_invalid_fields(client):
    with pytest.raises(ValueError):
        client.get_records("incident", fields=("number", "short_description,sys_id"))


def test_rejects_invalid_limit_and_offset(client):
    with pytest.raises(ValueError):
        client.get_records("incident", limit=101)
    with pytest.raises(ValueError):
        client.get_records("incident", offset=-1)


def test_get_records_sends_expected_parameters(client):
    client.session.get = Mock(return_value=response_with([{"number": "INC001"}]))
    result = client.get_records("incident", fields=("number",), limit=5, offset=10)
    assert result == [{"number": "INC001"}]
    args, kwargs = client.session.get.call_args
    assert args[0] == "https://example.service-now.com/api/now/table/incident"
    assert kwargs["params"]["sysparm_limit"] == 5
    assert kwargs["params"]["sysparm_offset"] == 10
    assert kwargs["params"]["sysparm_fields"] == "number"
    assert kwargs["timeout"] == 20


def test_get_all_records_fetches_multiple_pages(client):
    client.get_records = Mock(side_effect=[
        [{"number": "INC001"}, {"number": "INC002"}],
        [{"number": "INC003"}],
    ])
    result = client.get_all_records("incident", page_size=2, max_records=10)
    assert [record["number"] for record in result] == ["INC001", "INC002", "INC003"]
    assert client.get_records.call_args_list[0].kwargs["offset"] == 0
    assert client.get_records.call_args_list[1].kwargs["offset"] == 2


def test_get_all_records_respects_max_records(client):
    client.get_records = Mock(return_value=[{"number": f"INC{i:03}"} for i in range(3)])
    result = client.get_all_records("incident", page_size=3, max_records=5)
    assert len(result) == 5
    assert client.get_records.call_count == 2
    assert client.get_records.call_args_list[1].kwargs["limit"] == 2


def test_get_all_records_validates_bounds(client):
    with pytest.raises(ValueError):
        client.get_all_records("incident", page_size=101)
    with pytest.raises(ValueError):
        client.get_all_records("incident", max_records=0)


def test_http_errors_are_propagated(client):
    response = Mock()
    response.status_code = 401
    response.raise_for_status.side_effect = requests.HTTPError("Unauthorized")
    client.session.get = Mock(return_value=response)
    with pytest.raises(requests.HTTPError):
        client.get_records("incident")


@patch("src.servicenow_client.requests.post")
def test_oauth_client_credentials_creates_bearer_client(mock_post, monkeypatch):
    monkeypatch.setenv("SERVICENOW_INSTANCE", "https://example.service-now.com")
    monkeypatch.setenv("SERVICENOW_CLIENT_ID", "client-id")
    monkeypatch.setenv("SERVICENOW_CLIENT_SECRET", "client-secret")
    monkeypatch.setenv("SERVICENOW_OAUTH_SCOPE", "incident_read")
    mock_post.return_value = token_response("test-token")

    oauth_client = ServiceNowClient.from_oauth_environment()

    assert oauth_client.session.headers["Authorization"] == "Bearer test-token"
    assert mock_post.call_args.args[0] == "https://example.service-now.com/oauth_token.do"
    assert mock_post.call_args.kwargs["data"]["grant_type"] == "client_credentials"
    assert mock_post.call_args.kwargs["data"]["scope"] == "incident_read"


@patch("src.servicenow_client.requests.post")
def test_oauth_requires_access_token(mock_post, monkeypatch):
    monkeypatch.setenv("SERVICENOW_INSTANCE", "https://example.service-now.com")
    monkeypatch.setenv("SERVICENOW_CLIENT_ID", "client-id")
    monkeypatch.setenv("SERVICENOW_CLIENT_SECRET", "client-secret")
    response = Mock()
    response.json.return_value = {"token_type": "Bearer"}
    response.raise_for_status.return_value = None
    mock_post.return_value = response

    with pytest.raises(RuntimeError, match="access_token"):
        ServiceNowClient.from_oauth_environment()


@patch("src.servicenow_client.requests.post")
def test_oauth_token_is_cached_until_near_expiry(mock_post):
    mock_post.return_value = token_response("cached-token", expires_in=600)
    provider = _OAuthTokenProvider(
        "https://example.service-now.com/oauth_token.do",
        "client-id",
        "client-secret",
        refresh_buffer=30,
    )

    assert provider.get_token() == "cached-token"
    assert provider.get_token() == "cached-token"
    assert mock_post.call_count == 1


@patch("src.servicenow_client.requests.post")
def test_oauth_token_refreshes_when_expired(mock_post):
    mock_post.side_effect = [
        token_response("first-token", expires_in=120),
        token_response("second-token", expires_in=120),
    ]
    provider = _OAuthTokenProvider(
        "https://example.service-now.com/oauth_token.do",
        "client-id",
        "client-secret",
        refresh_buffer=10,
    )

    with patch("src.servicenow_client.time.monotonic", side_effect=[100.0, 100.0, 211.0, 211.0]):
        assert provider.get_token() == "first-token"
        assert provider.get_token() == "second-token"
    assert mock_post.call_count == 2


@patch("src.servicenow_client.requests.post")
def test_oauth_short_lived_token_uses_smaller_refresh_buffer(mock_post):
    mock_post.side_effect = [
        token_response("short-lived-token", expires_in=30),
        token_response("replacement-token", expires_in=30),
    ]
    provider = _OAuthTokenProvider(
        "https://example.service-now.com/oauth_token.do",
        "client-id",
        "client-secret",
        refresh_buffer=60,
    )

    # With a 30-second token, the effective refresh buffer is 3 seconds,
    # rather than the default 60 seconds.
    with patch(
        "src.servicenow_client.time.monotonic",
        side_effect=[100.0, 100.0, 120.0, 128.0, 128.0],
    ):
        assert provider.get_token() == "short-lived-token"
        assert provider.get_token() == "short-lived-token"
        assert provider.get_token() == "replacement-token"

    assert mock_post.call_count == 2


@patch("src.servicenow_client.requests.post")
def test_oauth_refreshes_once_after_table_api_unauthorized(mock_post):
    mock_post.side_effect = [
        token_response("old-token"),
        token_response("new-token"),
    ]
    provider = _OAuthTokenProvider(
        "https://example.service-now.com/oauth_token.do",
        "client-id",
        "client-secret",
    )
    client = ServiceNowClient(
        "https://example.service-now.com",
        bearer_token=provider.get_token(),
        token_provider=provider,
    )
    unauthorized = response_with([], status_code=401)
    unauthorized.raise_for_status.side_effect = requests.HTTPError("Unauthorized")
    client.session.get = Mock(
        side_effect=[unauthorized, response_with([{"number": "INC001"}])]
    )

    assert client.get_records("incident", fields=("number",)) == [{"number": "INC001"}]
    assert client.session.headers["Authorization"] == "Bearer new-token"
    assert client.session.get.call_count == 2
    assert mock_post.call_count == 2


@patch("src.servicenow_client.requests.post")
def test_oauth_rejects_invalid_expiry(mock_post):
    response = Mock()
    response.json.return_value = {"access_token": "token", "expires_in": "invalid"}
    response.raise_for_status.return_value = None
    mock_post.return_value = response
    provider = _OAuthTokenProvider(
        "https://example.service-now.com/oauth_token.do",
        "client-id",
        "client-secret",
    )

    with pytest.raises(RuntimeError, match="invalid expires_in"):
        provider.get_token()


@patch("src.servicenow_client.requests.post")
def test_oauth_token_endpoint_errors_are_propagated(mock_post):
    response = Mock()
    response.raise_for_status.side_effect = requests.HTTPError("Token endpoint unavailable")
    mock_post.return_value = response
    provider = _OAuthTokenProvider(
        "https://example.service-now.com/oauth_token.do",
        "client-id",
        "client-secret",
    )

    with pytest.raises(requests.HTTPError, match="Token endpoint unavailable"):
        provider.get_token()
