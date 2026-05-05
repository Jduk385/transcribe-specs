"""
app.py
──────
TUI interactivo para transcribe-specs.
Maneja toda la interacción con el usuario (questionary) y delega a runner.
"""

import os
from pathlib import Path

import questionary

from src.cli import runner


# ── Helpers de listado ────────────────────────────────────────────────────────

def _list_projects() -> list:
    """Retorna los nombres de subcarpetas en videos/ como proyectos disponibles."""
    try:
        entries = os.listdir("videos")
        return [e for e in entries if os.path.isdir(os.path.join("videos", e))]
    except FileNotFoundError:
        return []


def _list_videos(project: str) -> list:
    """Retorna los archivos de video en videos/{project}/."""
    try:
        return os.listdir(f"videos/{project}")
    except FileNotFoundError:
        return []


def _list_transcriptions(project: str) -> list:
    """Retorna los archivos .txt y .json en output/{project}/transcriptions/."""
    try:
        entries = os.listdir(f"output/{project}/transcriptions")
        return [f for f in entries if f.endswith(".json") or f.endswith(".txt")]
    except FileNotFoundError:
        return []


def _list_specs(project: str) -> list:
    """Retorna los archivos .md en output/{project}/specs/."""
    try:
        entries = os.listdir(f"output/{project}/specs")
        return [f for f in entries if f.endswith(".md")]
    except FileNotFoundError:
        return []


# ── Helpers de resumen ────────────────────────────────────────────────────────

def _print_jira_summary(results: list[dict]) -> None:
    """Imprime un resumen legible de los resultados de publicación en Jira.

    Args:
        results: Lista de dicts retornada por publish_specs(), cada uno con
                 las claves: file, key, url, status, error.
    """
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


# ── Handlers de pasos ─────────────────────────────────────────────────────────

def _handle_transcribe(project: str) -> None:
    """Maneja el paso Transcribir."""
    videos = _list_videos(project)
    if not videos:
        print(f"No hay videos en videos/{project}/")
        return

    video_name = questionary.select(
        f"Seleccioná un video de videos/{project}/:",
        choices=videos,
    ).ask()

    video_path = f"videos/{project}/{video_name}"
    runner.run_transcribe(project, video_path)


def _handle_specgen(project: str) -> None:
    """Maneja el paso Generar specs."""
    transcriptions = _list_transcriptions(project)
    if not transcriptions:
        print(f"No hay transcripciones en output/{project}/transcriptions/")
        return

    json_name = questionary.select(
        f"Seleccioná una transcripción de output/{project}/transcriptions/:",
        choices=transcriptions,
    ).ask()

    json_path = f"output/{project}/transcriptions/{json_name}"
    runner.run_specgen(project, json_path)


def _handle_jira(project: str) -> None:
    """Maneja el paso Publicar Jira con selección múltiple de specs."""
    specs = _list_specs(project)
    if not specs:
        print(f"No hay specs en output/{project}/specs/")
        return

    selected = questionary.checkbox(
        "Seleccioná los specs a publicar en Jira:",
        choices=specs,
    ).ask()

    if not selected:
        print("No se seleccionó ningún spec.")
        return

    selected_paths = [f"output/{project}/specs/{name}" for name in selected]
    results = runner.run_jira(project, files=selected_paths)
    _print_jira_summary(results)


def _handle_pipeline(project: str) -> None:
    """Maneja el paso Pipeline completo."""
    runner.run_pipeline(project)


# ── Menú principal ────────────────────────────────────────────────────────────

_STEPS = [
    "Transcribir",
    "Generar specs",
    "Publicar Jira",
    "Pipeline completo",
    "Salir",
]

_STEP_HANDLERS = {
    "Transcribir": _handle_transcribe,
    "Generar specs": _handle_specgen,
    "Publicar Jira": _handle_jira,
    "Pipeline completo": _handle_pipeline,
}


def main() -> None:
    """Punto de entrada del TUI interactivo de transcribe-specs."""
    projects = _list_projects()
    if not projects:
        print("No hay proyectos disponibles en videos/")
        return

    project = questionary.select(
        "Seleccioná un proyecto:",
        choices=projects,
    ).ask()

    while True:
        step = questionary.select(
            "¿Qué querés hacer?",
            choices=_STEPS,
        ).ask()

        if step == "Salir":
            return

        handler = _STEP_HANDLERS.get(step)
        if handler:
            handler(project)
