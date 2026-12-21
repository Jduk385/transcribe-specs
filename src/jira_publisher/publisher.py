"""
publisher.py
────────────
Orquesta el pipeline completo: validar entorno → leer .md → mapear → publicar.

Uso:
    python src/jira_publisher/publisher.py --input output/specs/

Variables de entorno requeridas:
    JIRA_URL               - URL base Jira (https://org.atlassian.net)
    JIRA_EMAIL             - Email del usuario Jira
    JIRA_API_TOKEN         - API Token de Jira
    JIRA_PROJECT_KEY       - Clave del proyecto Jira (ej: PROA)
    JIRA_CLASIFICACION_ID  - ID de la opción "Clasificación Historia" (ej: 10851)

Variables de entorno opcionales:
    JIRA_EPIC_KEY          - Clave de la épica padre (ej: PROA-260550)
"""

import argparse
import os
import sys
from glob import glob
from pathlib import Path

import requests

try:
    from dotenv import load_dotenv

    def _load_repo_dotenv() -> None:
        load_dotenv(dotenv_path=Path(__file__).resolve().parents[2] / ".env")


    _load_repo_dotenv()
except ImportError:
    pass  # python-dotenv es opcional

from src.jira_publisher.reader import parse_spec
from src.jira_publisher.mapper import to_jira_payload
from src.jira_publisher.client import JiraClient


_REQUIRED_VARS = [
    "JIRA_URL", "JIRA_EMAIL", "JIRA_API_TOKEN",
    "JIRA_PROJECT_KEY", "JIRA_CLASIFICACION_ID",
]

_OPTIONAL_VARS = ["JIRA_EPIC_KEY"]


def validate_env() -> dict:
    """Verifica que las variables de entorno requeridas estén presentes.

    Comprueba todas las vars de una vez y lanza SystemExit listando
    TODAS las faltantes (no una por una).

    Returns:
        Dict con las 4 variables de entorno validadas.

    Raises:
        SystemExit: Si falta al menos una variable requerida.
    """
    missing = [var for var in _REQUIRED_VARS if not os.environ.get(var)]

    if missing:
        sys.exit(
            "[ERROR] Faltan las siguientes variables de entorno:\n"
            + "\n".join(f"  - {var}" for var in missing)
            + "\nCreá un archivo .env o exportalas en tu shell."
        )

    return {var: os.environ[var] for var in _REQUIRED_VARS}


def publish_specs(
    input_dir: str = "output/specs",
    files: list[str] | None = None,
) -> list[dict]:
    """Orquesta la publicación de specs en Jira.

    Para cada archivo .md en ``input_dir``:
      1. Parsea el spec (reader.parse_spec)
      2. Construye el payload ADF (mapper.to_jira_payload)
      3. Publica el issue (client.JiraClient.create_issue)

    Comportamiento ante errores:
      - 400 Bad Request: registra el error y continúa con
        el siguiente archivo.
      - 401/403 Auth error: propaga SystemExit
        (fail-fast, para toda la ejecución).

    Args:
        input_dir: Directorio con los archivos .md a publicar.
            Ignorado si se pasa ``files``.
        files: Lista explícita de paths .md a publicar. Si se pasa,
            se ignora ``input_dir`` y no se hace glob.

    Returns:
        list[dict] con una entrada por archivo::

            {
                "file":   str,       # ruta del archivo procesado
                "key":    str|None,  # clave del issue creado o actualizado
                "url":    str|None,  # URL del issue en Jira
                "status": str,       # "created" | "updated" | "error"
                "error":  str|None,  # mensaje de error si status=="error"
            }
    """
    env = validate_env()

    client = JiraClient(
        url=env["JIRA_URL"],
        email=env["JIRA_EMAIL"],
        token=env["JIRA_API_TOKEN"],
    )
    project_key = env["JIRA_PROJECT_KEY"]
    clasificacion_id = env["JIRA_CLASIFICACION_ID"]
    epic_key = os.environ.get("JIRA_EPIC_KEY", "")

    md_files = (
        sorted(files)
        if files is not None
        else sorted(glob(str(Path(input_dir) / "*.md")))
    )
    results: list[dict] = []

    for md_path in md_files:
        result: dict = {
            "file": md_path,
            "key": None,
            "url": None,
            "status": "error",
            "error": None,
        }

        try:
            spec = parse_spec(md_path)
            payload = to_jira_payload(
                spec,
                project_key=project_key,
                clasificacion_id=clasificacion_id,
                epic_key=epic_key,
            )
            title = payload["fields"]["summary"]
            issuetype_id = payload["fields"]["issuetype"]["id"]

            existing_key = client.search_by_summary(
                project_key, title, issuetype_id
            )

            if existing_key:
                desc_payload = {
                    "fields": {"description": payload["fields"]["description"]}
                }
                client.update_issue(existing_key, desc_payload)
                result["key"] = existing_key
                result["url"] = f"{env['JIRA_URL'].rstrip('/')}/browse/{existing_key}"
                result["status"] = "updated"
            else:
                response = client.create_issue(payload)
                result["key"] = response.get("key")
                result["url"] = response.get("self")
                result["status"] = "created"

        except requests.HTTPError as exc:
            # 400 → skip y continuar
            result["error"] = str(exc)

        except (ValueError, KeyError) as exc:
            # Archivo malformado → skip y continuar
            result["error"] = str(exc)

        # SystemExit (401/403) se propaga sin capturar → fail-fast
        results.append(result)

    return results


# ── CLI ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description=(
            "Publica specs Markdown como issues en Jira Cloud."
        )
    )
    parser.add_argument(
        "--input",
        default="output/specs",
        help=(
            "Directorio con los archivos .md a publicar "
            "(default: output/specs)"
        ),
    )
    args = parser.parse_args()

    print(f"[INFO] Leyendo specs de: {args.input}")
    results = publish_specs(input_dir=args.input)

    created = [r for r in results if r["status"] == "created"]
    errors = [r for r in results if r["status"] == "error"]

    print(f"\n[OK] {len(created)} issues creados, {len(errors)} errores.")
    for r in created:
        print(f"  ✓ {r['key']} ← {Path(r['file']).name}")
    for r in errors:
        print(f"  ✗ {Path(r['file']).name}: {r['error']}")
