"""
reader.py
─────────
Parsea archivos .md de especificación generados por specgen.

Uso:
    from src.jira_publisher.reader import parse_spec
    spec = parse_spec("output/specs/story.md")
"""

import re
from pathlib import Path


# Regex patterns
_FRONTMATTER_RE = re.compile(r'^---\n(.*?)\n---', re.DOTALL)
_TITLE_RE = re.compile(r'title:\s*"?([^"\n]+)"?')
_CRITERIA_RE = re.compile(r'^- \[[ x]\] (.+)$', re.MULTILINE)


def parse_spec(path: str) -> dict:
    """Parsea un archivo .md de especificación y devuelve un dict estructurado.

    El archivo debe contener:
      - Bloque YAML frontmatter (entre ``---``) con campo ``title``
      - Sección ``## Historia de Usuario``
      - Sección ``## Criterios de Aceptación``

    Args:
        path: Ruta al archivo .md.

    Returns:
        Dict con claves:
          - ``title`` (str): título del ticket
          - ``user_story`` (str): texto de la historia de usuario
          - ``criteria`` (list[str]): lista de criterios de aceptación

    Raises:
        ValueError: Si faltan secciones requeridas o el frontmatter no contiene
                    el campo ``title``.
    """
    content = Path(path).read_text(encoding="utf-8")

    # ── 1. Extraer frontmatter ───────────────────────────────────────────────
    fm_match = _FRONTMATTER_RE.match(content)
    if not fm_match:
        raise ValueError(
            f"El archivo '{path}' no contiene frontmatter "
            "YAML (bloque ---).\n"
            "Se requiere un bloque title en el frontmatter."
        )

    frontmatter = fm_match.group(1)
    title_match = _TITLE_RE.search(frontmatter)
    if not title_match:
        raise ValueError(
            f"El frontmatter de '{path}' no contiene el campo title."
        )
    title = title_match.group(1).strip()

    # ── 2. Extraer Historia de Usuario ───────────────────────────────────────
    story_match = re.search(
        r'## Historia de Usuario\n\n(.+?)(?=\n## |\Z)',
        content,
        re.DOTALL,
    )
    if not story_match:
        raise ValueError(
            f"El archivo '{path}' no contiene la sección "
            "'## Historia de Usuario'."
        )
    user_story = story_match.group(1).strip()

    # ── 3. Extraer Criterios de Aceptación ───────────────────────────────────
    if "## Criterios de Aceptación" not in content:
        raise ValueError(
            f"El archivo '{path}' no contiene la sección "
            "'## Criterios de Aceptación'."
        )

    # Extraer sólo la porción del texto bajo la sección de criterios
    criteria_section = content.split("## Criterios de Aceptación", 1)[1]
    criteria = _CRITERIA_RE.findall(criteria_section)

    return {
        "title": title,
        "user_story": user_story,
        "criteria": criteria,
    }
