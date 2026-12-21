"""
test_specgen_cli.py
───────────────────
Tests para generate_specs() y el CLI argparse (src/specgen/specgen.py).

Escenarios del spec:
  - Standard execution with defaults: load → generate → format → write
  - Custom parameters: --model y --output son respetados
"""

import json
import os
from unittest.mock import MagicMock, patch
from pathlib import Path


# ── Helper ───────────────────────────────────────────────────────────────────

def _make_mock_provider(stories):
    """Crea un proveedor LLM mockeado que devuelve `stories`."""
    mock_provider = MagicMock()
    mock_provider.generate.return_value = stories
    return mock_provider


SAMPLE_STORIES = [
    {
        "title": "Login con OAuth",
        "role": "usuario registrado",
        "action": "iniciar sesión con Google",
        "benefit": "no recordar contraseñas",
        "acceptance_criteria": [
            "Botón visible",
            "Flujo OAuth completo",
            "Sesión creada",
        ],
    }
]


# ── Escenario 1: Standard execution with defaults ────────────────────────────

def test_generate_specs_calls_pipeline_in_order(tmp_path):
    """generate_specs() debe invocar load → generate → format → write."""
    # Preparar input .txt
    input_file = tmp_path / "transcript.txt"
    input_file.write_text("Necesitamos login con OAuth.", encoding="utf-8")
    output_dir = str(tmp_path / "output" / "specs")

    mock_provider = _make_mock_provider(SAMPLE_STORIES)

    with patch(
        "src.specgen.specgen.get_provider",
        return_value=mock_provider,
    ) as mock_get_provider:
        from src.specgen.specgen import generate_specs
        paths = generate_specs(str(input_file), output_dir=output_dir)

    # get_provider fue llamado con el modelo default (None para Copilot CLI)
    mock_get_provider.assert_called_once_with(model=None)
    # generate fue llamado con el texto cargado
    mock_provider.generate.assert_called_once_with(
        "Necesitamos login con OAuth."
    )
    # Se retorna lista de rutas
    assert len(paths) == 1
    assert paths[0].endswith(".md")


def test_generate_specs_writes_files_to_output_dir(tmp_path):
    """generate_specs() debe escribir archivos en el directorio de salida."""
    input_file = tmp_path / "transcript.txt"
    input_file.write_text("Necesitamos login con OAuth.", encoding="utf-8")
    output_dir = str(tmp_path / "specs")

    mock_provider = _make_mock_provider(SAMPLE_STORIES)

    with patch("src.specgen.specgen.get_provider", return_value=mock_provider):
        from src.specgen.specgen import generate_specs
        paths = generate_specs(str(input_file), output_dir=output_dir)

    assert os.path.isfile(paths[0])
    with open(paths[0], encoding="utf-8") as f:
        content = f.read()
    assert "Login con OAuth" in content


# ── Escenario 2: Custom parameters ───────────────────────────────────────────

def test_generate_specs_respects_custom_model(tmp_path):
    """generate_specs() debe pasar el modelo custom a get_provider()."""
    input_file = tmp_path / "transcript.txt"
    input_file.write_text("Texto de prueba.", encoding="utf-8")
    output_dir = str(tmp_path / "out")

    mock_provider = _make_mock_provider(SAMPLE_STORIES)

    with patch(
        "src.specgen.specgen.get_provider",
        return_value=mock_provider,
    ) as mock_get_provider:
        from src.specgen.specgen import generate_specs
        generate_specs(
            str(input_file), model="gemini-2.5-pro", output_dir=output_dir
        )

    mock_get_provider.assert_called_once_with(model="gemini-2.5-pro")


def test_generate_specs_respects_custom_output_dir(tmp_path):
    """generate_specs() debe escribir en el directorio custom."""
    input_file = tmp_path / "transcript.txt"
    input_file.write_text("Texto de prueba.", encoding="utf-8")
    custom_output = str(tmp_path / "my" / "custom" / "dir")

    mock_provider = _make_mock_provider(SAMPLE_STORIES)

    with patch("src.specgen.specgen.get_provider", return_value=mock_provider):
        from src.specgen.specgen import generate_specs
        paths = generate_specs(str(input_file), output_dir=custom_output)

    assert os.path.isdir(custom_output)
    for path in paths:
        assert path.startswith(custom_output)


def test_generate_specs_with_json_input(tmp_path):
    """generate_specs() debe funcionar con archivos .json como entrada."""
    data = {"text": "Necesitamos dashboard de métricas.", "language": "es"}
    input_file = tmp_path / "transcript.json"
    input_file.write_text(json.dumps(data), encoding="utf-8")
    output_dir = str(tmp_path / "specs")

    mock_provider = _make_mock_provider(SAMPLE_STORIES)

    with patch("src.specgen.specgen.get_provider", return_value=mock_provider):
        from src.specgen.specgen import generate_specs
        paths = generate_specs(str(input_file), output_dir=output_dir)

    mock_provider.generate.assert_called_once_with(
        "Necesitamos dashboard de métricas."
    )
    assert len(paths) == 1


def test_specgen_loads_dotenv_from_repo_root():
    """El módulo usa un path explícito al .env del repo."""
    expected = Path(__file__).resolve().parents[1] / ".env"

    with patch("dotenv.load_dotenv") as mock_load_dotenv:
        import importlib
        import src.specgen.specgen as specgen_module

        importlib.reload(specgen_module)

    mock_load_dotenv.assert_called_with(dotenv_path=expected)
