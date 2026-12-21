"""
test_publisher.py
─────────────────
Tests para validate_env() y publish_specs() (src/jira_publisher/publisher.py).

Escenarios del spec:
  - validate_env() con todas las vars presentes → retorna dict
  - validate_env() con vars faltantes → SystemExit listando TODAS
  - publish_specs() procesa múltiples .md y retorna list[dict]
  - publish_specs() continúa tras 400 (skip con error)
  - publish_specs() corta en 401/403 (SystemExit propagado)
  - publish_specs() resultado contiene {file, key, url, status, error}
  - publish_specs() usa JIRA_PROJECT_KEY al mapear payloads
  - publish_specs() pasa JIRA_EPIC_KEY al mapper cuando está presente
  - publish_specs() omite epic_key cuando JIRA_EPIC_KEY no está en el env
"""

import os
import importlib
import pytest
import requests
from pathlib import Path
from unittest.mock import patch, MagicMock

from src.jira_publisher.publisher import validate_env, publish_specs


VALID_MD_CONTENT = """\
---
title: "Historia de Prueba"
type: user-story
priority: medium
---

## Historia de Usuario

Como tester quiero probar el publisher para verificar la integración.

## Criterios de Aceptación

- [ ] El publisher lee el archivo
- [ ] El publisher crea el issue en Jira
"""

VALID_ENV = {
    "JIRA_URL": "https://example.atlassian.net",
    "JIRA_EMAIL": "user@example.com",
    "JIRA_API_TOKEN": "token-abc",
    "JIRA_PROJECT_KEY": "PROA",
    "JIRA_CLASIFICACION_ID": "10851",
}


# ── Helpers ──────────────────────────────────────────────────────────────────

def _write_md(
    tmp_path: Path,
    filename: str,
    content: str = VALID_MD_CONTENT,
) -> Path:
    """Escribe un archivo .md en tmp_path y retorna su path."""
    md = tmp_path / filename
    md.write_text(content, encoding="utf-8")
    return md


def _make_mock_client(key: str = "PROA-1") -> MagicMock:
    """Crea un JiraClient mockeado que retorna un issue exitoso (flujo create)."""
    mock_client = MagicMock()
    jira_url = VALID_ENV["JIRA_URL"]
    mock_client.search_by_summary.return_value = None
    mock_client.create_issue.return_value = {
        "key": key,
        "self": f"{jira_url}/rest/api/3/issue/10001",
    }
    return mock_client


# ── validate_env ─────────────────────────────────────────────────────────────

def test_validate_env_returns_dict_when_all_present():
    """validate_env() con todas las vars retorna dict con los valores."""
    with patch.dict(os.environ, VALID_ENV, clear=False):
        result = validate_env()

    assert result["JIRA_URL"] == "https://example.atlassian.net"
    assert result["JIRA_PROJECT_KEY"] == "PROA"


def test_validate_env_raises_system_exit_when_missing():
    """validate_env() sin vars requeridas lanza SystemExit."""
    env_without_jira = {
        k: v for k, v in os.environ.items()
        if k not in VALID_ENV
    }
    with patch.dict(os.environ, env_without_jira, clear=True):
        with pytest.raises(SystemExit) as exc_info:
            validate_env()

    error_msg = str(exc_info.value)
    # Debe listar TODAS las faltantes de una vez
    assert "JIRA_URL" in error_msg
    assert "JIRA_EMAIL" in error_msg
    assert "JIRA_API_TOKEN" in error_msg
    assert "JIRA_PROJECT_KEY" in error_msg


def test_validate_env_lists_only_missing_vars():
    """validate_env() solo lista las vars que faltan, no las presentes."""
    partial_env = {
        "JIRA_URL": "https://example.atlassian.net",
        "JIRA_EMAIL": "x@x.com",
    }
    env_without_jira = {
        k: v for k, v in os.environ.items()
        if k not in VALID_ENV
    }
    env_without_jira.update(partial_env)

    with patch.dict(os.environ, env_without_jira, clear=True):
        with pytest.raises(SystemExit) as exc_info:
            validate_env()

    error_msg = str(exc_info.value)
    # Las faltantes aparecen
    assert "JIRA_API_TOKEN" in error_msg
    assert "JIRA_PROJECT_KEY" in error_msg
    # Las presentes NO aparecen en el mensaje de error
    assert "JIRA_URL" not in error_msg
    assert "JIRA_EMAIL" not in error_msg


# ── publish_specs ────────────────────────────────────────────────────────────

_PATCH_CLIENT = "src.jira_publisher.publisher.JiraClient"


def test_publish_specs_returns_list_of_dicts(tmp_path):
    """publish_specs() retorna list[dict] con un entry por archivo."""
    _write_md(tmp_path, "story1.md")

    mock_client = _make_mock_client("PROA-1")

    with patch.dict(os.environ, VALID_ENV):
        with patch(_PATCH_CLIENT, return_value=mock_client):
            results = publish_specs(str(tmp_path))

    assert len(results) == 1
    assert results[0]["status"] == "created"
    assert results[0]["key"] == "PROA-1"


def test_publish_specs_result_has_required_fields(tmp_path):
    """Cada resultado tiene: file, key, url, status, error."""
    _write_md(tmp_path, "story1.md")
    mock_client = _make_mock_client("PROA-42")

    with patch.dict(os.environ, VALID_ENV):
        with patch(_PATCH_CLIENT, return_value=mock_client):
            results = publish_specs(str(tmp_path))

    r = results[0]
    assert "file" in r
    assert "key" in r
    assert "url" in r
    assert "status" in r
    assert "error" in r
    assert r["error"] is None
    assert r["key"] == "PROA-42"


def test_publish_specs_processes_multiple_files(tmp_path):
    """publish_specs() procesa todos los .md del directorio."""
    _write_md(tmp_path, "story1.md")
    _write_md(tmp_path, "story2.md")

    base_url = VALID_ENV["JIRA_URL"]
    mock_client = MagicMock()
    mock_client.search_by_summary.return_value = None
    mock_client.create_issue.side_effect = [
        {"key": "PROA-1", "self": f"{base_url}/rest/api/3/issue/1"},
        {"key": "PROA-2", "self": f"{base_url}/rest/api/3/issue/2"},
    ]

    with patch.dict(os.environ, VALID_ENV):
        with patch(_PATCH_CLIENT, return_value=mock_client):
            results = publish_specs(str(tmp_path))

    assert len(results) == 2
    keys = {r["key"] for r in results}
    assert keys == {"PROA-1", "PROA-2"}


def test_publish_specs_continues_after_400(tmp_path):
    """publish_specs() continúa procesando tras un error 400 (skip)."""
    _write_md(tmp_path, "story1.md")
    _write_md(tmp_path, "story2.md")

    mock_resp_400 = MagicMock()
    mock_resp_400.status_code = 400

    base_url = VALID_ENV["JIRA_URL"]
    mock_client = MagicMock()
    mock_client.search_by_summary.return_value = None
    mock_client.create_issue.side_effect = [
        requests.HTTPError(response=mock_resp_400),
        {"key": "PROA-2", "self": f"{base_url}/rest/api/3/issue/2"},
    ]

    with patch.dict(os.environ, VALID_ENV):
        with patch(_PATCH_CLIENT, return_value=mock_client):
            results = publish_specs(str(tmp_path))

    assert len(results) == 2
    error_results = [r for r in results if r["status"] == "error"]
    ok_results = [r for r in results if r["status"] == "created"]
    assert len(error_results) == 1
    assert len(ok_results) == 1


def test_publish_specs_error_result_has_error_message(tmp_path):
    """El resultado de un 400 tiene status='error' y error no nulo."""
    _write_md(tmp_path, "story1.md")

    mock_resp_400 = MagicMock()
    mock_resp_400.status_code = 400

    mock_client = MagicMock()
    mock_client.search_by_summary.return_value = None
    mock_client.create_issue.side_effect = requests.HTTPError(
        "Payload inválido", response=mock_resp_400
    )

    with patch.dict(os.environ, VALID_ENV):
        with patch(_PATCH_CLIENT, return_value=mock_client):
            results = publish_specs(str(tmp_path))

    assert results[0]["status"] == "error"
    assert results[0]["error"] is not None
    assert results[0]["key"] is None


def test_publish_specs_propagates_system_exit_on_auth_error(tmp_path):
    """publish_specs() propaga SystemExit en 401/403 (fail-fast)."""
    _write_md(tmp_path, "story1.md")
    _write_md(tmp_path, "story2.md")

    mock_client = MagicMock()
    mock_client.search_by_summary.return_value = None
    mock_client.create_issue.side_effect = SystemExit(
        "[ERROR] Autenticación fallida (401)."
    )

    with patch.dict(os.environ, VALID_ENV):
        with patch(_PATCH_CLIENT, return_value=mock_client):
            with pytest.raises(SystemExit):
                publish_specs(str(tmp_path))


def test_publish_specs_uses_project_key_from_env(tmp_path):
    """publish_specs() pasa JIRA_PROJECT_KEY al mapper."""
    _write_md(tmp_path, "story1.md")

    mock_client = _make_mock_client("CUSTOM-1")
    env = {**VALID_ENV, "JIRA_PROJECT_KEY": "CUSTOM"}

    captured_payloads: list[dict] = []

    def capture_payload(payload: dict) -> dict:
        captured_payloads.append(payload)
        return {
            "key": "CUSTOM-1",
            "self": (
                "https://example.atlassian.net"
                "/rest/api/3/issue/1"
            ),
        }

    mock_client.create_issue.side_effect = capture_payload

    with patch.dict(os.environ, env):
        with patch(_PATCH_CLIENT, return_value=mock_client):
            publish_specs(str(tmp_path))

    assert captured_payloads[0]["fields"]["project"]["key"] == "CUSTOM"


# ── Escenario: JIRA_EPIC_KEY ──────────────────────────────────────────────────

def test_publish_specs_passes_epic_key_to_mapper(tmp_path):
    """publish_specs() pasa JIRA_EPIC_KEY al mapper cuando está presente."""
    _write_md(tmp_path, "story1.md")

    mock_client = _make_mock_client("PROA-1")
    env = {**VALID_ENV, "JIRA_EPIC_KEY": "PROA-260550"}

    captured_payloads: list[dict] = []

    def capture_payload(payload: dict) -> dict:
        captured_payloads.append(payload)
        return {
            "key": "PROA-1",
            "self": "https://example.atlassian.net/rest/api/3/issue/1",
        }

    mock_client.create_issue.side_effect = capture_payload

    with patch.dict(os.environ, env):
        with patch(_PATCH_CLIENT, return_value=mock_client):
            publish_specs(str(tmp_path))

    fields = captured_payloads[0]["fields"]
    assert fields["parent"] == {"key": "PROA-260550"}
    assert fields["customfield_10014"] == "PROA-260550"


# ── publish_specs con files=[...] ────────────────────────────────────────────

def test_publish_specs_with_files_uses_only_those_files(tmp_path):
    """publish_specs(files=[...]) usa solo los archivos indicados, sin glob.

    SC-04: DADO que se llama publish_specs(files=["path/a.md","path/b.md"])
    ENTONCES solo se procesan esos 2 archivos, no se hace glob del directorio.
    """
    file_a = _write_md(tmp_path, "spec-a.md")
    file_b = _write_md(tmp_path, "spec-b.md")
    # Escribir un tercero que NO debe procesarse
    _write_md(tmp_path, "spec-c.md")

    base_url = VALID_ENV["JIRA_URL"]
    mock_client = MagicMock()
    mock_client.search_by_summary.return_value = None
    mock_client.create_issue.side_effect = [
        {"key": "PROA-1", "self": f"{base_url}/rest/api/3/issue/1"},
        {"key": "PROA-2", "self": f"{base_url}/rest/api/3/issue/2"},
    ]

    with patch.dict(os.environ, VALID_ENV):
        with patch(_PATCH_CLIENT, return_value=mock_client):
            results = publish_specs(files=[str(file_a), str(file_b)])

    # Solo deben procesarse los 2 archivos pasados, no los 3 del directorio
    assert len(results) == 2
    processed_files = {r["file"] for r in results}
    assert str(file_a) in processed_files
    assert str(file_b) in processed_files
    assert str(tmp_path / "spec-c.md") not in processed_files


def test_publish_specs_with_files_all_created(tmp_path):
    """publish_specs(files=[...]) retorna status='created' por cada archivo.

    Triangulación de SC-04: verifica que el procesamiento es correcto,
    no solo que se seleccionan los archivos.
    """
    file_a = _write_md(tmp_path, "story-x.md")

    mock_client = _make_mock_client("PROA-99")

    with patch.dict(os.environ, VALID_ENV):
        with patch(_PATCH_CLIENT, return_value=mock_client):
            results = publish_specs(files=[str(file_a)])

    assert len(results) == 1
    assert results[0]["status"] == "created"
    assert results[0]["key"] == "PROA-99"
    assert results[0]["file"] == str(file_a)


def test_publish_specs_omits_epic_key_when_not_set(tmp_path):
    """publish_specs() omite parent y customfield_10014 si JIRA_EPIC_KEY no está."""
    _write_md(tmp_path, "story1.md")

    mock_client = _make_mock_client("PROA-1")
    env = {k: v for k, v in VALID_ENV.items()}  # sin JIRA_EPIC_KEY

    captured_payloads: list[dict] = []

    def capture_payload(payload: dict) -> dict:
        captured_payloads.append(payload)
        return {
            "key": "PROA-1",
            "self": "https://example.atlassian.net/rest/api/3/issue/1",
        }

    mock_client.create_issue.side_effect = capture_payload

    # Nos aseguramos que JIRA_EPIC_KEY no esté en el entorno
    env_without_epic = {
        k: v for k, v in os.environ.items()
        if k != "JIRA_EPIC_KEY"
    }
    env_without_epic.update(env)

    with patch.dict(os.environ, env_without_epic, clear=True):
        with patch(_PATCH_CLIENT, return_value=mock_client):
            publish_specs(str(tmp_path))

    fields = captured_payloads[0]["fields"]
    assert "parent" not in fields
    assert "customfield_10014" not in fields


# ── T4: Flujo upsert ──────────────────────────────────────────────────────────

def test_publish_creates_when_not_found(tmp_path):
    """publish_specs() → search retorna None → crea → status 'created'."""
    _write_md(tmp_path, "story1.md")

    mock_client = MagicMock()
    mock_client.search_by_summary.return_value = None
    mock_client.create_issue.return_value = {
        "key": "PROA-1",
        "self": f"{VALID_ENV['JIRA_URL']}/rest/api/3/issue/1",
    }

    with patch.dict(os.environ, VALID_ENV):
        with patch(_PATCH_CLIENT, return_value=mock_client):
            results = publish_specs(str(tmp_path))

    assert results[0]["status"] == "created"
    mock_client.search_by_summary.assert_called_once()
    mock_client.create_issue.assert_called_once()
    mock_client.update_issue.assert_not_called()


def test_publish_updates_when_found(tmp_path):
    """publish_specs() → search retorna key existente → actualiza → status 'updated'."""
    _write_md(tmp_path, "story1.md")

    mock_client = MagicMock()
    mock_client.search_by_summary.return_value = "PROA-42"

    with patch.dict(os.environ, VALID_ENV):
        with patch(_PATCH_CLIENT, return_value=mock_client):
            results = publish_specs(str(tmp_path))

    assert results[0]["status"] == "updated"
    assert results[0]["key"] == "PROA-42"
    mock_client.update_issue.assert_called_once()
    mock_client.create_issue.assert_not_called()


def test_publish_updated_result_has_key_and_url(tmp_path):
    """publish_specs() status 'updated' incluye key y url correctas."""
    _write_md(tmp_path, "story1.md")

    mock_client = MagicMock()
    mock_client.search_by_summary.return_value = "PROA-42"

    with patch.dict(os.environ, VALID_ENV):
        with patch(_PATCH_CLIENT, return_value=mock_client):
            results = publish_specs(str(tmp_path))

    r = results[0]
    assert r["key"] == "PROA-42"
    assert "PROA-42" in r["url"]
    assert r["error"] is None


def test_publish_error_on_search_exception(tmp_path):
    """publish_specs() → error en search → status 'error', continúa con siguiente."""
    _write_md(tmp_path, "story1.md")
    _write_md(tmp_path, "story2.md")

    mock_client = MagicMock()
    mock_client.search_by_summary.side_effect = [
        requests.HTTPError("search failed"),
        None,
    ]
    mock_client.create_issue.return_value = {
        "key": "PROA-2",
        "self": f"{VALID_ENV['JIRA_URL']}/rest/api/3/issue/2",
    }

    with patch.dict(os.environ, VALID_ENV):
        with patch(_PATCH_CLIENT, return_value=mock_client):
            results = publish_specs(str(tmp_path))

    error_results = [r for r in results if r["status"] == "error"]
    ok_results = [r for r in results if r["status"] == "created"]
    assert len(error_results) == 1
    assert len(ok_results) == 1


def test_publisher_loads_dotenv_from_repo_root():
    """El módulo usa un path explícito al .env del repo."""
    expected = Path(__file__).resolve().parents[1] / ".env"

    with patch("dotenv.load_dotenv") as mock_load_dotenv:
        import src.jira_publisher.publisher as publisher_module

        importlib.reload(publisher_module)

    mock_load_dotenv.assert_called_with(dotenv_path=expected)
