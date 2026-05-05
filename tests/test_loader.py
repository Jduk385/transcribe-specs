"""
test_loader.py
──────────────
Tests para load_transcript() (src/specgen/loader.py).

Escenarios del spec:
  - Read valid text file
  - Read valid JSON file (extrae campo "text")
  - Empty input file → ValueError
  - Invalid JSON / missing "text" field → ValueError
"""

import json
import pytest
from src.specgen.loader import load_transcript


# ── Escenario 1: Read valid text file ────────────────────────────────────────

def test_load_txt_returns_full_content(tmp_path):
    """Un archivo .txt válido devuelve su contenido completo."""
    txt_file = tmp_path / "transcript.txt"
    txt_file.write_text(
        "Necesitamos un módulo de login con OAuth.", encoding="utf-8"
    )

    result = load_transcript(str(txt_file))

    assert result == "Necesitamos un módulo de login con OAuth."


# ── Escenario 2: Read valid JSON file ────────────────────────────────────────

def test_load_json_extracts_text_field(tmp_path):
    """Un archivo .json con campo 'text' devuelve el valor de ese campo."""
    data = {
        "text": "El sistema necesita autenticación por huella.",
        "language": "es",
    }
    json_file = tmp_path / "transcript.json"
    json_file.write_text(json.dumps(data), encoding="utf-8")

    result = load_transcript(str(json_file))

    assert result == "El sistema necesita autenticación por huella."


# ── Escenario 3: Empty input file ────────────────────────────────────────────

def test_load_empty_txt_raises_value_error(tmp_path):
    """Un archivo .txt vacío lanza ValueError."""
    empty_file = tmp_path / "empty.txt"
    empty_file.write_text("", encoding="utf-8")

    with pytest.raises(ValueError, match="vacío|empty"):
        load_transcript(str(empty_file))


def test_load_json_with_empty_text_raises_value_error(tmp_path):
    """Un .json con campo 'text' vacío lanza ValueError."""
    data = {"text": "   "}
    json_file = tmp_path / "empty_text.json"
    json_file.write_text(json.dumps(data), encoding="utf-8")

    with pytest.raises(ValueError, match="vacío|empty"):
        load_transcript(str(json_file))


# ── Escenario 4: Invalid JSON / missing 'text' field ─────────────────────────

def test_load_malformed_json_raises_value_error(tmp_path):
    """Un .json malformado lanza ValueError."""
    bad_file = tmp_path / "bad.json"
    bad_file.write_text("{not valid json}", encoding="utf-8")

    with pytest.raises(ValueError, match="JSON|json"):
        load_transcript(str(bad_file))


def test_load_json_missing_text_field_raises_value_error(tmp_path):
    """Un .json sin campo 'text' lanza ValueError."""
    data = {"transcript": "Sin campo text"}
    json_file = tmp_path / "no_text.json"
    json_file.write_text(json.dumps(data), encoding="utf-8")

    with pytest.raises(ValueError, match="text"):
        load_transcript(str(json_file))


def test_load_unsupported_format_raises_value_error(tmp_path):
    """Un archivo con extensión no soportada lanza ValueError."""
    bad_file = tmp_path / "video.mp4"
    bad_file.write_text("binary content", encoding="utf-8")

    with pytest.raises(ValueError, match="formato|format|extensión"):
        load_transcript(str(bad_file))
