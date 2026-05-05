"""
runner.py
─────────
Invoca los 3 módulos de procesamiento (transcribe, specgen, jira_publisher)
con lazy imports para evitar cargar faster_whisper en el arranque del TUI.
"""

import os
from pathlib import Path


def run_transcribe(project: str, video_path: str) -> str:
    """Transcribe un video y retorna el path al JSON generado.

    Args:
        project:    Nombre del proyecto (subcarpeta en videos/).
        video_path: Ruta al archivo de video.

    Returns:
        Path al JSON de transcripción generado.
    """
    from src.transcribe import transcribe_video  # lazy import

    output_dir = f"output/{project}/transcriptions"
    os.makedirs(output_dir, exist_ok=True)
    transcribe_video(input_path=video_path, output_dir=output_dir)
    stem = Path(video_path).stem
    return f"{output_dir}/{stem}_transcription.json"


def run_specgen(project: str, json_path: str) -> list:
    """Genera specs a partir de una transcripción JSON.

    Args:
        project:   Nombre del proyecto.
        json_path: Path al JSON de transcripción.

    Returns:
        Lista de paths a los archivos .md generados.
    """
    from src.specgen.specgen import generate_specs  # lazy import

    output_dir = f"output/{project}/specs"
    return generate_specs(input_path=json_path, output_dir=output_dir)


def run_jira(project: str, files: list[str] | None = None) -> list:
    """Publica specs en Jira.

    Args:
        project: Nombre del proyecto.
        files:   Lista opcional de paths .md a publicar. Si se pasa,
                 solo esos archivos se publican (sin glob del directorio).

    Returns:
        Lista de resultados de publicación.
    """
    from src.jira_publisher.publisher import publish_specs  # lazy import

    if files:
        return publish_specs(files=files)
    return publish_specs(input_dir=f"output/{project}/specs")


def run_pipeline(project: str) -> None:
    """Encadena transcribe → specgen → jira para todos los videos del proyecto.

    Si no hay videos en videos/{project}/, imprime un mensaje y retorna
    sin ejecutar ninguno de los pasos.

    Args:
        project: Nombre del proyecto.
    """
    videos_dir = f"videos/{project}"
    video_files = os.listdir(videos_dir)

    if not video_files:
        print(f"No hay videos en videos/{project}/")
        return

    for filename in video_files:
        video_path = f"{videos_dir}/{filename}"
        json_path = run_transcribe(project, video_path)
        run_specgen(project, json_path)

    results = run_jira(project)
    _print_jira_summary(results)


def _print_jira_summary(results: list[dict]) -> None:
    """Imprime un resumen de los resultados de publicación en Jira.

    Args:
        results: Lista de dicts con claves: file, key, url, status, error.
    """
    from pathlib import Path

    created = [r for r in results if r["status"] == "created"]
    updated = [r for r in results if r["status"] == "updated"]
    errors = [r for r in results if r["status"] == "error"]

    print()
    for r in created:
        print(f"  ✓ {r['key']} ← {Path(r['file']).name} (creado)")
    for r in updated:
        print(f"  ↻ {r['key']} ← {Path(r['file']).name} (actualizado)")
    for r in errors:
        print(f"  ✗ {Path(r['file']).name}: {r['error']}")

    parts = []
    if created:
        parts.append(f"{len(created)} creado{'s' if len(created) != 1 else ''}")
    if updated:
        parts.append(f"{len(updated)} actualizado{'s' if len(updated) != 1 else ''}")
    if errors:
        parts.append(f"{len(errors)} error{'es' if len(errors) != 1 else ''}")

    print(f"\n  {'─' * 40}")
    print(f"  {', '.join(parts) if parts else 'Sin resultados'}")
    print()
