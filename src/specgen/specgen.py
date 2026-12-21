"""
specgen.py
──────────
Genera historias de usuario (User Stories) en Markdown a partir de
transcripciones.

Uso:
    python src/specgen/specgen.py --input output/mi_transcripcion.json
    python src/specgen/specgen.py --input output/mi_transcripcion.txt \
        --model gemini-2.5-pro --output output/specs
"""

import argparse
from pathlib import Path

try:
    from dotenv import load_dotenv

    def _load_repo_dotenv() -> None:
        load_dotenv(dotenv_path=Path(__file__).resolve().parents[2] / ".env")


    _load_repo_dotenv()
except ImportError:
    pass  # python-dotenv es opcional; variables del entorno se usan si no está

from src.specgen.loader import load_transcript
from src.specgen.llm import get_provider, DEFAULT_MODEL
from src.specgen.formatter import format_stories
from src.specgen.writer import write_specs


def generate_specs(
    input_path: str,
    model: str | None = DEFAULT_MODEL,
    output_dir: str = "output/specs",
) -> list[str]:
    """Orquesta el pipeline completo: load → generate → format → write.

    Args:
        input_path:  Ruta al archivo de transcripción (.txt o .json).
        model:       Identificador del modelo LLM (default: DEFAULT_MODEL).
        output_dir:  Directorio donde se guardarán los archivos .md.

    Returns:
        Lista de rutas de los archivos escritos.
    """
    print(f"[INFO] Input         : {input_path}")
    print(f"[INFO] Modelo        : {model}")
    print(f"[INFO] Output dir    : {output_dir}")

    # ── 1. Cargar transcript ────────────────────────────────────────────────
    print("[INFO] Cargando transcripción...")
    transcript = load_transcript(input_path)
    print(f"[INFO] Texto cargado : {len(transcript)} caracteres")

    # ── 2. Generar historias via LLM ────────────────────────────────────────
    print("[INFO] Generando historias de usuario con LLM (puede tardar)...")
    provider = get_provider(model=model)
    stories = provider.generate(transcript)
    print(f"[INFO] Historias generadas: {len(stories)}")

    # ── 3. Formatear a Markdown ─────────────────────────────────────────────
    print("[INFO] Formateando historias...")
    formatted = format_stories(stories)

    # ── 4. Escribir archivos ────────────────────────────────────────────────
    print(f"[INFO] Escribiendo archivos en '{output_dir}'...")
    written = write_specs(formatted, output_dir=output_dir)

    # ── Resumen ─────────────────────────────────────────────────────────────
    print(f"\n[OK] {len(written)} historias de usuario generadas.")
    for path in written:
        print(f"[OK] → {path}")

    print(f"\n{'─'*60}")
    print(f"Vista previa: {written[0]}" if written else "")
    if written:
        with open(written[0], encoding="utf-8") as f:
            preview = f.read()
        print(preview[:500] + ("..." if len(preview) > 500 else ""))
    print(f"{'─'*60}")

    return written


# ── CLI ──────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description=(
            "Generación de User Stories a partir de "
            "transcripciones usando LLM"
        )
    )
    parser.add_argument(
        "--input",
        required=True,
        help="Ruta al archivo de transcripción (.txt o .json)",
    )
    parser.add_argument(
        "--model",
        default=DEFAULT_MODEL,
        help=f"Modelo LLM a usar (default: {DEFAULT_MODEL})",
    )
    parser.add_argument(
        "--output",
        default="output/specs",
        help="Directorio de salida para los .md (default: output/specs)",
    )
    parser.add_argument(
        "--language",
        default=None,
        help="Idioma de las historias (reservado para uso futuro)",
    )
    args = parser.parse_args()

    generate_specs(
        input_path=args.input,
        model=args.model,
        output_dir=args.output,
    )
