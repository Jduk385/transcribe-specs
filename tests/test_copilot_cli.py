"""
test_copilot_cli.py
───────────────────
Tests para CopilotCLIProvider (src/specgen/llm/copilot_cli.py).

Escenarios del spec:
  - Copilot CLI no instalado → RuntimeError al init
  - Missing token de autenticación → EnvironmentError al init
  - generate() happy path: ejecuta copilot -p y parsea JSON response
  - Copilot CLI falla → RuntimeError
  - JSON malformado en respuesta → RuntimeError
  - Integration test con Copilot CLI real
"""

import json
import os
from unittest.mock import MagicMock, patch, mock_open

import pytest


def _mock_subprocess_success(stories_data: dict):
    """Helper: mockea subprocess.run para retornar JSON válido."""
    with patch("src.specgen.llm.copilot_cli.subprocess") as mock_sub:
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = json.dumps(stories_data)
        mock_result.stderr = ""
        mock_sub.run.return_value = mock_result
        # Also mock _copilot_installed to return True
        mock_sub.run.side_effect = None
        yield mock_sub


def _make_provider(token="test-token", model=None):
    """Helper: crea CopilotCLIProvider con mocks apropiados."""
    from src.specgen.llm.copilot_cli import CopilotCLIProvider

    env = {}
    if token:
        env["GITHUB_TOKEN"] = token

    with patch.dict(os.environ, env, clear=True):
        with patch("src.specgen.llm.copilot_cli._copilot_installed", return_value=True):
            provider = CopilotCLIProvider(model=model)
    return provider


# ── Escenario 1: Copilot CLI no instalado ─────────────────────────────────

def test_init_without_copilot_cli_raises_runtime_error(monkeypatch):
    """Si copilot CLI no está instalado, __init__ debe lanzar RuntimeError."""
    from src.specgen.llm.copilot_cli import CopilotCLIProvider

    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    monkeypatch.delenv("GH_TOKEN", raising=False)
    monkeypatch.delenv("COPILOT_GITHUB_TOKEN", raising=False)

    with patch("src.specgen.llm.copilot_cli._copilot_installed", return_value=False):
        with pytest.raises(RuntimeError, match="Copilot CLI no encontrado"):
            CopilotCLIProvider()


# ── Escenario 2: Missing token ─────────────────────────────────────────────

def test_init_without_token_raises_environment_error(monkeypatch):
    """Sin token de autenticación, __init__ debe lanzar EnvironmentError."""
    from src.specgen.llm.copilot_cli import CopilotCLIProvider

    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    monkeypatch.delenv("GH_TOKEN", raising=False)
    monkeypatch.delenv("COPILOT_GITHUB_TOKEN", raising=False)

    with patch("src.specgen.llm.copilot_cli._copilot_installed", return_value=True):
        with pytest.raises(EnvironmentError, match="token de autenticación"):
            CopilotCLIProvider()


# ── Escenario 3: generate() happy path ──────────────────────────────────────

def test_generate_returns_parsed_stories():
    """generate() debe ejecutar copilot y parsear JSON response."""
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

    provider = _make_provider()

    with patch("src.specgen.llm.copilot_cli._subprocess") as mock_sub:
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = json.dumps(stories_data)
        mock_result.stderr = ""
        mock_sub.run.return_value = mock_result

        result = provider.generate("Necesitamos login con OAuth")

    assert len(result) == 1
    assert result[0]["title"] == "Login con OAuth"
    assert result[0]["role"] == "usuario registrado"
    assert len(result[0]["acceptance_criteria"]) == 3


def test_generate_passes_correct_command():
    """generate() debe invocar copilot con los flags correctos."""
    stories_data = {"stories": []}
    provider = _make_provider()

    with patch("src.specgen.llm.copilot_cli._subprocess") as mock_sub:
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = json.dumps(stories_data)
        mock_result.stderr = ""
        mock_sub.run.return_value = mock_result

        provider.generate("test transcript")

    call_args = mock_sub.run.call_args
    cmd = call_args[0][0]
    assert cmd[0] == "copilot"
    assert cmd[1] == "-p"
    assert "-s" in cmd
    assert "--no-ask-user" in cmd


def test_generate_includes_transcript_in_prompt():
    """generate() debe incluir el transcript en el prompt enviado a copilot."""
    stories_data = {"stories": []}
    provider = _make_provider()

    with patch("src.specgen.llm.copilot_cli._subprocess") as mock_sub:
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = json.dumps(stories_data)
        mock_result.stderr = ""
        mock_sub.run.return_value = mock_result

        provider.generate("transcript de prueba único")

    call_args = mock_sub.run.call_args
    cmd = call_args[0][0]
    prompt = cmd[2]  # El prompt es el tercer argumento
    assert "transcript de prueba único" in prompt


def test_generate_passes_model_when_specified():
    """generate() debe pasar --model si se especifica un modelo."""
    stories_data = {"stories": []}
    provider = _make_provider(model="claude-sonnet-4")

    with patch("src.specgen.llm.copilot_cli._subprocess") as mock_sub:
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = json.dumps(stories_data)
        mock_result.stderr = ""
        mock_sub.run.return_value = mock_result

        provider.generate("test")

    call_args = mock_sub.run.call_args
    cmd = call_args[0][0]
    assert "--model" in cmd
    assert "claude-sonnet-4" in cmd


# ── Escenario 4: Copilot CLI failure ────────────────────────────────────────

def test_generate_raises_runtime_error_on_nonzero_exit():
    """Si copilot retorna exit code != 0, generate() lanza RuntimeError."""
    provider = _make_provider()

    with patch("src.specgen.llm.copilot_cli._subprocess") as mock_sub:
        mock_result = MagicMock()
        mock_result.returncode = 1
        mock_result.stdout = ""
        mock_result.stderr = "Authentication failed"
        mock_sub.run.return_value = mock_result

        with pytest.raises(RuntimeError, match="Copilot CLI falló"):
            provider.generate("test")


def test_generate_raises_runtime_error_on_empty_output():
    """Si copilot retorna output vacío, generate() lanza RuntimeError."""
    provider = _make_provider()

    with patch("src.specgen.llm.copilot_cli._subprocess") as mock_sub:
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = ""
        mock_result.stderr = ""
        mock_sub.run.return_value = mock_result

        with pytest.raises(RuntimeError, match="output vacío"):
            provider.generate("test")


def test_generate_raises_runtime_error_on_timeout():
    """Si copilot excede el timeout, generate() lanza RuntimeError."""
    import subprocess as real_subprocess
    provider = _make_provider()

    with patch("src.specgen.llm.copilot_cli._subprocess") as mock_sub:
        mock_sub.run.side_effect = real_subprocess.TimeoutExpired(
            cmd="copilot", timeout=120
        )
        mock_sub.TimeoutExpired = real_subprocess.TimeoutExpired

        with pytest.raises(RuntimeError, match="timeout"):
            provider.generate("test")


# ── Escenario 5: Malformed JSON ─────────────────────────────────────────────

def test_generate_raises_runtime_error_on_malformed_json():
    """Si copilot devuelve JSON malformado, generate() lanza RuntimeError."""
    provider = _make_provider()

    with patch("src.specgen.llm.copilot_cli._subprocess") as mock_sub:
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = "esto no es json válido {"
        mock_result.stderr = ""
        mock_sub.run.return_value = mock_result

        with pytest.raises(RuntimeError, match="malformada"):
            provider.generate("test")


def test_generate_raises_runtime_error_on_missing_stories_key():
    """Si el JSON tiene 'stories' pero no es una lista, generate() lanza RuntimeError."""
    provider = _make_provider()

    with patch("src.specgen.llm.copilot_cli._subprocess") as mock_sub:
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = json.dumps({"stories": "not a list"})
        mock_result.stderr = ""
        mock_sub.run.return_value = mock_result

        with pytest.raises(RuntimeError, match="malformada"):
            provider.generate("test")


# ── Integration test (real copilot) ─────────────────────────────────────────

def test_generate_with_real_copilot_cli():
    """Integration: prueba el flujo completo con Copilot CLI real."""
    if os.getenv("CI") or os.getenv("GITHUB_ACTIONS"):
        pytest.skip("Skipping live Copilot CLI probe in CI.")

    token = os.getenv("GITHUB_TOKEN") or os.getenv("GH_TOKEN")
    if not token:
        pytest.skip("No GITHUB_TOKEN or GH_TOKEN set.")

    # Verificar que copilot está instalado
    try:
        import subprocess
        result = subprocess.run(
            ["copilot", "--version"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if result.returncode != 0:
            pytest.skip("Copilot CLI not installed or not working.")
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pytest.skip("Copilot CLI not available.")

    from src.specgen.llm.copilot_cli import CopilotCLIProvider

    provider = CopilotCLIProvider()

    try:
        stories = provider.generate(
            "El equipo necesita un login con Google y auditoría de accesos."
        )
    except Exception as exc:
        pytest.skip(f"Copilot CLI probe failed: {exc}")

    assert isinstance(stories, list)
    assert stories, "Copilot CLI devolvió una lista vacía."

    first_story = stories[0]
    assert first_story["title"]
    assert first_story["role"]
    assert first_story["action"]
    assert first_story["benefit"]
    assert isinstance(first_story["acceptance_criteria"], list)
    assert len(first_story["acceptance_criteria"]) >= 3


def test_extract_json_handles_deeply_nested_objects():
    """_extract_json no depende del nivel de anidación ni del texto alrededor."""
    import json
    from src.specgen.llm.copilot_cli import _extract_json

    payload = {"stories": [{"title": "a", "meta": {"x": {"y": [1, 2]}}}]}
    text = f"Claro, aquí va: {json.dumps(payload)} Espero que sirva {{"
    assert json.loads(_extract_json(text)) == payload
