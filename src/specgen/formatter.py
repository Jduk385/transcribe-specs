"""
formatter.py
────────────
Convierte historias de usuario estructuradas a Markdown con YAML frontmatter.

Uso:
    from src.specgen.formatter import format_stories
    pairs = format_stories(stories)  # [(filename, content), ...]
"""

import re


_REQUIRED_FIELDS = ("title", "acceptance_criteria")


def _slugify(text: str) -> str:
    """Convierte un título a slug para nombre de archivo.

    Args:
        text: Título original.

    Returns:
        Slug en minúsculas con guiones, sin caracteres especiales.
    """
    text = text.lower()
    text = re.sub(r"[áàäâ]", "a", text)
    text = re.sub(r"[éèëê]", "e", text)
    text = re.sub(r"[íìïî]", "i", text)
    text = re.sub(r"[óòöô]", "o", text)
    text = re.sub(r"[úùüû]", "u", text)
    text = re.sub(r"ñ", "n", text)
    text = re.sub(r"[^a-z0-9\s-]", "", text)
    text = re.sub(r"[\s_]+", "-", text.strip())
    text = re.sub(r"-{2,}", "-", text)
    return text


def _validate_story(story: dict) -> None:
    """Valida que un dict de historia tenga los campos requeridos.

    Args:
        story: Diccionario con los datos de la historia.

    Raises:
        ValueError: Si falta algún campo requerido o
                    'acceptance_criteria' está vacío.
    """
    for field in _REQUIRED_FIELDS:
        if field not in story:
            raise ValueError(
                f"El campo requerido '{field}' falta en la historia. "
                f"Campos presentes: {list(story.keys())}"
            )
    if not story["acceptance_criteria"]:
        raise ValueError(
            "El campo 'acceptance_criteria' no puede estar vacío. "
            "El LLM debe generar al menos un criterio de aceptación."
        )


def _render_story(index: int, story: dict) -> tuple[str, str]:
    """Renderiza una historia a (filename, markdown_content).

    Args:
        index: Índice 1-based de la historia (para el nombre de archivo).
        story: Diccionario con los datos de la historia.

    Returns:
        Tuple de (filename, markdown_content).
    """
    title = story.get("title", "Historia sin título")
    role = story.get("role", "usuario")
    action = story.get("action", "realizar una acción")
    benefit = story.get("benefit", "obtener un beneficio")
    criteria = story.get("acceptance_criteria", [])

    slug = _slugify(title)
    filename = f"us-{index:03d}-{slug}.md"

    criteria_lines = "\n".join(f"- [ ] {c}" for c in criteria)

    content = (
        f'---\n'
        f'title: "{title}"\n'
        f'type: user-story\n'
        f'priority: medium\n'
        f'---\n'
        f'\n'
        f'## Historia de Usuario\n'
        f'\n'
        f'Como {role} quiero {action} para {benefit}.\n'
        f'\n'
        f'## Criterios de Aceptación\n'
        f'\n'
        f'{criteria_lines}\n'
    )

    return filename, content


def format_stories(stories: list[dict]) -> list[tuple[str, str]]:
    """Convierte historias estructuradas a pares (filename, markdown).

    Valida cada historia antes de renderizarla. Si alguna falla validación,
    lanza ``ValueError`` con información del campo faltante.

    Args:
        stories: Lista de dicts con claves title, role, action, benefit,
                 acceptance_criteria.

    Returns:
        Lista de tuples (filename, markdown_content) en el mismo orden.

    Raises:
        ValueError: Si alguna historia tiene campos requeridos faltantes
                    o vacíos.
    """
    for story in stories:
        _validate_story(story)

    return [_render_story(i + 1, story) for i, story in enumerate(stories)]
