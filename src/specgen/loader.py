"""
loader.py
─────────
Carga transcripciones desde archivos .txt o .json.

Uso:
    from src.specgen.loader import load_transcript
    text = load_transcript("output/mi_video_transcription.json")
"""

import json
from pathlib import Path


def load_transcript(path: str) -> str:
    """Lee un archivo de transcripción y devuelve el texto plano.

    Soporta:
      - ``.txt``: devuelve el contenido completo.
      - ``.json``: extrae el campo ``text``.

    Args:
        path: Ruta al archivo de transcripción.

    Returns:
        Texto plano de la transcripción.

    Raises:
        ValueError: Si el formato no es soportado, el archivo está vacío,
                    el JSON es inválido o falta el campo ``text``.
    """
    p = Path(path)
    suffix = p.suffix.lower()

    if suffix == ".txt":
        text = p.read_text(encoding="utf-8")
    elif suffix == ".json":
        raw = p.read_text(encoding="utf-8")
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ValueError(
                f"El archivo JSON '{path}' es inválido: {exc}"
            ) from exc
        if "text" not in data:
            raise ValueError(
                f"El archivo JSON '{path}' no contiene el campo 'text'."
            )
        text = data["text"]
    else:
        raise ValueError(
            f"Extensión '{suffix}' no soportada. "
            "Usá archivos .txt o .json (formato de salida de transcribe.py)."
        )

    if not text or not text.strip():
        raise ValueError(
            f"El archivo '{path}' está vacío (empty). "
            "No hay texto que procesar."
        )

    return text
