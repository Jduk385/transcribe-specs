"""
test_client.py
──────────────
Tests para JiraClient (src/jira_publisher/client.py).

Escenarios del spec:
  - Creación exitosa → retorna dict con key y URL
  - 401/403 → SystemExit (fail-fast)
  - 400 → requests.HTTPError (caller maneja skip)
  - 429 → retry con backoff 1s/2s/4s, máx 3 intentos
  - 429 agotado (3 intentos) → requests.HTTPError
  - _request_with_retry reutilizable (refactor interno)
  - search_by_summary → retorna key exacto o None
  - update_issue → PUT con payload, retorna None
"""

import base64
import pytest
import requests
from unittest.mock import patch, MagicMock, call

from src.jira_publisher.client import JiraClient


JIRA_URL = "https://example.atlassian.net"
EMAIL = "user@example.com"
TOKEN = "api-token-abc"
PAYLOAD = {"fields": {"summary": "Test story"}}


def _make_response(
    status_code: int, json_data: dict | None = None
) -> MagicMock:
    """Crea un mock de requests.Response."""
    mock_resp = MagicMock()
    mock_resp.status_code = status_code
    mock_resp.json.return_value = json_data or {}
    mock_resp.raise_for_status.side_effect = (
        None if status_code < 400
        else requests.HTTPError(response=mock_resp)
    )
    return mock_resp


# ── Escenario 1: Creación exitosa ────────────────────────────────────────────

def test_client_create_issue_returns_response_dict():
    """create_issue() exitoso retorna el dict de la respuesta Jira."""
    response_data = {
        "id": "10001",
        "key": "PROA-42",
        "self": f"{JIRA_URL}/rest/api/3/issue/10001",
    }
    mock_resp = _make_response(201, response_data)
    client, _ = _make_client_with_session_mock(mock_resp)

    result = client.create_issue(PAYLOAD)

    assert result["key"] == "PROA-42"


def test_client_uses_basic_auth_header():
    """create_issue() usa Basic Auth con base64(email:token)."""
    expected_token = base64.b64encode(f"{EMAIL}:{TOKEN}".encode()).decode()
    mock_resp = _make_response(201, {"key": "PROA-1"})
    client, mock_session = _make_client_with_session_mock(mock_resp)

    client.create_issue(PAYLOAD)

    # Los headers se configuran en la sesión al inicializar
    update_calls = mock_session.headers.update.call_args_list
    assert len(update_calls) == 1
    headers = update_calls[0][0][0]
    assert headers.get("Authorization") == f"Basic {expected_token}"


def test_client_posts_to_correct_endpoint():
    """create_issue() hace POST a /rest/api/3/issue."""
    mock_resp = _make_response(201, {"key": "PROA-1"})
    client, mock_session = _make_client_with_session_mock(mock_resp)

    client.create_issue(PAYLOAD)

    called_url = mock_session.request.call_args[0][1]
    assert called_url == f"{JIRA_URL}/rest/api/3/issue"


# ── Escenario 2: 401/403 → SystemExit ────────────────────────────────────────

def test_client_401_raises_system_exit():
    """create_issue() con 401 llama sys.exit() (fail-fast)."""
    mock_resp = _make_response(401)
    client, _ = _make_client_with_session_mock(mock_resp)

    with pytest.raises(SystemExit):
        client.create_issue(PAYLOAD)


def test_client_403_raises_system_exit():
    """create_issue() con 403 llama sys.exit() (fail-fast)."""
    mock_resp = _make_response(403)
    client, _ = _make_client_with_session_mock(mock_resp)

    with pytest.raises(SystemExit):
        client.create_issue(PAYLOAD)


# ── Escenario 3: 400 → requests.HTTPError ────────────────────────────────────

def test_client_400_raises_http_error():
    """create_issue() con 400 lanza requests.HTTPError (caller maneja skip)."""
    mock_resp = _make_response(400)
    client, _ = _make_client_with_session_mock(mock_resp)

    with pytest.raises(requests.HTTPError):
        client.create_issue(PAYLOAD)


# ── Escenario 4: 429 → retry con backoff ────────────────────────────────────

def test_client_429_retries_and_succeeds_on_second_attempt():
    """create_issue() con 429 reintenta y tiene éxito en el 2do intento."""
    rate_limited = _make_response(429)
    success = _make_response(201, {"key": "PROA-10"})
    client, _ = _make_client_with_session_mock(rate_limited, success)

    with patch("time.sleep") as mock_sleep:
        result = client.create_issue(PAYLOAD)

    assert result["key"] == "PROA-10"
    mock_sleep.assert_called_once_with(1)


def test_client_429_uses_exponential_backoff():
    """429 usa backoff 1s/2s antes de éxito en 3er intento."""
    rate_limited_1 = _make_response(429)
    rate_limited_2 = _make_response(429)
    success = _make_response(201, {"key": "PROA-11"})
    client, _ = _make_client_with_session_mock(rate_limited_1, rate_limited_2, success)

    with patch("time.sleep") as mock_sleep:
        result = client.create_issue(PAYLOAD)

    assert result["key"] == "PROA-11"
    assert mock_sleep.call_args_list == [call(1), call(2)]


def test_client_429_succeeds_on_fourth_attempt():
    """429,429,429,201 → éxito en el 4to intento (3 retries)."""
    rate_limited = _make_response(429)
    success = _make_response(201, {"key": "PROA-12"})
    client, _ = _make_client_with_session_mock(
        rate_limited, rate_limited, rate_limited, success
    )

    with patch("time.sleep") as mock_sleep:
        result = client.create_issue(PAYLOAD)

    assert result["key"] == "PROA-12"
    assert mock_sleep.call_args_list == [call(1), call(2), call(4)]


def test_client_429_exhausted_raises_http_error():
    """429,429,429,429 → falla tras 4 intentos (3 retries agotados)."""
    rate_limited = _make_response(429)
    client, _ = _make_client_with_session_mock(
        rate_limited, rate_limited, rate_limited, rate_limited
    )

    with patch("time.sleep"):
        with pytest.raises(requests.HTTPError):
            client.create_issue(PAYLOAD)


# ── Helpers para tests basados en Session ────────────────────────────────────

def _make_client_with_session_mock(*responses) -> tuple:
    """Crea JiraClient con self._session mockeada.

    Returns (client, mock_session) para que los tests puedan
    inspeccionar las llamadas a mock_session.request.
    """
    mock_session = MagicMock()
    mock_session.request.side_effect = list(responses)
    with patch("requests.Session", return_value=mock_session):
        client = JiraClient(JIRA_URL, EMAIL, TOKEN)
    return client, mock_session


# ── T1: _request_with_retry ──────────────────────────────────────────────────

def test_request_with_retry_success():
    """_request_with_retry() retorna la response en caso exitoso (200)."""
    mock_resp = _make_response(200, {"key": "PROA-1"})
    client, _ = _make_client_with_session_mock(mock_resp)

    resp = client._request_with_retry("GET", f"{JIRA_URL}/some/path")

    assert resp.status_code == 200


def test_request_with_retry_429_retries():
    """_request_with_retry() reintenta tras 429 y retorna la siguiente respuesta exitosa."""
    rate_limited = _make_response(429)
    success = _make_response(200, {"key": "PROA-1"})
    client, mock_session = _make_client_with_session_mock(rate_limited, success)

    with patch("time.sleep"):
        resp = client._request_with_retry("GET", f"{JIRA_URL}/some/path")

    assert resp.status_code == 200
    assert mock_session.request.call_count == 2


def test_request_with_retry_401_exits():
    """_request_with_retry() con 401 llama sys.exit() (fail-fast)."""
    mock_resp = _make_response(401)
    client, _ = _make_client_with_session_mock(mock_resp)

    with pytest.raises(SystemExit):
        client._request_with_retry("GET", f"{JIRA_URL}/some/path")


def test_request_with_retry_403_exits():
    """_request_with_retry() con 403 llama sys.exit() (fail-fast)."""
    mock_resp = _make_response(403)
    client, _ = _make_client_with_session_mock(mock_resp)

    with pytest.raises(SystemExit):
        client._request_with_retry("GET", f"{JIRA_URL}/some/path")


def test_request_with_retry_max_retries_exceeded():
    """429 en todos los intentos → raise HTTPError tras agotar MAX_RETRIES."""
    rate_limited = _make_response(429)
    client, _ = _make_client_with_session_mock(
        rate_limited, rate_limited, rate_limited, rate_limited
    )

    with patch("time.sleep"):
        with pytest.raises(requests.HTTPError):
            client._request_with_retry("GET", f"{JIRA_URL}/some/path")


# ── T2: search_by_summary ────────────────────────────────────────────────────

def test_search_by_summary_found():
    """search_by_summary() retorna la key cuando hay match exacto en summary."""
    issues_resp = {
        "issues": [
            {"key": "PROA-42", "fields": {"summary": "Login con Google"}},
        ]
    }
    mock_resp = _make_response(200, issues_resp)
    client, _ = _make_client_with_session_mock(mock_resp)

    key = client.search_by_summary("PROA", "Login con Google", "10001")

    assert key == "PROA-42"


def test_search_by_summary_not_found():
    """search_by_summary() retorna None cuando no hay issues."""
    mock_resp = _make_response(200, {"issues": []})
    client, _ = _make_client_with_session_mock(mock_resp)

    key = client.search_by_summary("PROA", "Login", "10001")

    assert key is None


def test_search_by_summary_filters_exact():
    """search_by_summary() filtra en Python: solo retorna el match exacto."""
    issues_resp = {
        "issues": [
            {"key": "PROA-10", "fields": {"summary": "Login con Google extra"}},
            {"key": "PROA-11", "fields": {"summary": "Login"}},
            {"key": "PROA-12", "fields": {"summary": "Login prefix"}},
        ]
    }
    mock_resp = _make_response(200, issues_resp)
    client, _ = _make_client_with_session_mock(mock_resp)

    key = client.search_by_summary("PROA", "Login", "10001")

    assert key == "PROA-11"


def test_search_by_summary_no_exact_match():
    """search_by_summary() retorna None si ningún summary coincide exactamente."""
    issues_resp = {
        "issues": [
            {"key": "PROA-10", "fields": {"summary": "Login con Google"}},
        ]
    }
    mock_resp = _make_response(200, issues_resp)
    client, _ = _make_client_with_session_mock(mock_resp)

    key = client.search_by_summary("PROA", "Login", "10001")

    assert key is None


# ── T3: update_issue ─────────────────────────────────────────────────────────

def test_update_issue_calls_put_204():
    """update_issue() hace PUT al endpoint correcto y retorna None."""
    mock_resp = _make_response(204)
    mock_resp.raise_for_status.side_effect = None
    client, mock_session = _make_client_with_session_mock(mock_resp)

    result = client.update_issue("PROA-42", {"fields": {"description": {}}})

    assert result is None
    call_args = mock_session.request.call_args
    assert call_args[0][0] == "PUT"
    assert "/rest/api/3/issue/PROA-42" in call_args[0][1]


def test_update_issue_sends_correct_payload():
    """update_issue() envía el payload correcto en el body JSON."""
    mock_resp = _make_response(204)
    mock_resp.raise_for_status.side_effect = None
    client, mock_session = _make_client_with_session_mock(mock_resp)

    payload = {"fields": {"description": {"type": "doc", "version": 1, "content": []}}}
    client.update_issue("PROA-42", payload)

    call_kwargs = mock_session.request.call_args[1]
    assert call_kwargs["json"] == payload
