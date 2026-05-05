"""
test_github_models.py
─────────────────────
Tests para GitHubModelsProvider (src/specgen/llm/github_models.py).

Escenarios del spec:
  - Missing GITHUB_TOKEN → EnvironmentError al init
  - generate() happy path: envía prompt correcto y parsea JSON response
  - LLM API failure / malformed JSON → RuntimeError
"""

import json
import os
import pytest
from unittest.mock import MagicMock, patch


def _make_provider(mock_client, token="test-token", model="gpt-5.4"):
    """Helper: crea GitHubModelsProvider con OpenAI mockeado."""
    from src.specgen.llm.github_models import GitHubModelsProvider
    with patch.dict(os.environ, {"GITHUB_TOKEN": token}):
        with patch(
            "src.specgen.llm.github_models.OpenAI",
            return_value=mock_client,
        ):
            provider = GitHubModelsProvider(model=model)
    # El provider ya tiene _client = mock_client
    return provider


# ── Escenario 1: Missing GITHUB_TOKEN ────────────────────────────────────────

def test_init_without_github_token_raises_environment_error(monkeypatch):
    """Sin GITHUB_TOKEN, __init__ debe lanzar EnvironmentError."""
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    from src.specgen.llm.github_models import GitHubModelsProvider
    with pytest.raises(EnvironmentError, match="GITHUB_TOKEN"):
        GitHubModelsProvider()


# ── Escenario 2: generate() happy path ───────────────────────────────────────

def test_generate_returns_parsed_stories():
    """generate() debe parsear JSON del LLM y retornar la lista."""
    stories_data = {
        "stories": [
            {
                "title": "Login con OAuth",
                "role": "usuario registrado",
                "action": "iniciar sesión con mi cuenta de Google",
                "benefit": "no tener que recordar otra contraseña",
                "acceptance_criteria": [
                    "El botón de Google aparece en la pantalla de login",
                    "Al hacer click se redirige al flujo OAuth de Google",
                    "Al volver se crea la sesión del usuario",
                ],
            }
        ]
    }

    mock_response = MagicMock()
    mock_response.choices[0].message.content = json.dumps(stories_data)
    mock_client = MagicMock()
    mock_client.chat.completions.create.return_value = mock_response

    provider = _make_provider(mock_client, model="gpt-5.4")
    result = provider.generate("Necesitamos login con OAuth")

    assert len(result) == 1
    assert result[0]["title"] == "Login con OAuth"
    assert result[0]["role"] == "usuario registrado"
    assert len(result[0]["acceptance_criteria"]) == 3


def test_generate_passes_transcript_as_user_message():
    """generate() debe enviar el transcript como mensaje de usuario al API."""
    stories_data = {
        "stories": [
            {
                "title": "T", "role": "r", "action": "a",
                "benefit": "b", "acceptance_criteria": ["c1", "c2", "c3"],
            }
        ]
    }
    mock_response = MagicMock()
    mock_response.choices[0].message.content = json.dumps(stories_data)
    mock_client = MagicMock()
    mock_client.chat.completions.create.return_value = mock_response

    transcript = "el transcript de prueba único"
    provider = _make_provider(mock_client)
    provider.generate(transcript)

    call_kwargs = mock_client.chat.completions.create.call_args
    messages = call_kwargs.kwargs.get(
        "messages", call_kwargs.args[0] if call_kwargs.args else []
    )
    user_messages = [m for m in messages if m["role"] == "user"]
    assert len(user_messages) == 1
    assert user_messages[0]["content"] == transcript


def test_generate_uses_json_object_response_format():
    """generate() debe usar response_format={'type': 'json_object'}."""
    stories_data = {"stories": []}
    mock_response = MagicMock()
    mock_response.choices[0].message.content = json.dumps(stories_data)
    mock_client = MagicMock()
    mock_client.chat.completions.create.return_value = mock_response

    provider = _make_provider(mock_client)
    provider.generate("texto")

    call_kwargs = mock_client.chat.completions.create.call_args
    response_format = call_kwargs.kwargs.get("response_format")
    assert response_format == {"type": "json_object"}


# ── Escenario 3: LLM API Failure / Malformed JSON ────────────────────────────

def test_generate_raises_runtime_error_on_api_exception():
    """Si API lanza excepción, generate() debe relanzar como RuntimeError."""
    mock_client = MagicMock()
    mock_client.chat.completions.create.side_effect = Exception("API timeout")

    provider = _make_provider(mock_client)
    with pytest.raises(RuntimeError, match="API|Falla|falla"):
        provider.generate("cualquier texto")


def test_generate_raises_runtime_error_on_malformed_json():
    """Si el LLM devuelve JSON malformado, generate() lanza RuntimeError."""
    mock_response = MagicMock()
    mock_response.choices[0].message.content = "esto no es json {"
    mock_client = MagicMock()
    mock_client.chat.completions.create.return_value = mock_response

    provider = _make_provider(mock_client)
    with pytest.raises(RuntimeError, match="malformada|Malformada"):
        provider.generate("cualquier texto")
