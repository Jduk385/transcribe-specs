"""
mapper.py
─────────
Convierte un spec dict en un payload Jira API v3 con descripción ADF.

Uso:
    from src.jira_publisher.mapper import to_jira_payload
    payload = to_jira_payload(spec, project_key="PROA")
"""

_ISSUETYPE_ID = "10011"


def _make_heading(text: str, level: int = 2) -> dict:
    """Construye un nodo ADF de tipo heading."""
    return {
        "type": "heading",
        "attrs": {"level": level},
        "content": [{"type": "text", "text": text}],
    }


def _make_paragraph(text: str) -> dict:
    """Construye un nodo ADF de tipo paragraph."""
    return {
        "type": "paragraph",
        "content": [{"type": "text", "text": text}],
    }


def _make_bullet_list(items: list[str]) -> dict:
    """Construye un nodo ADF de tipo bulletList."""
    return {
        "type": "bulletList",
        "content": [
            {
                "type": "listItem",
                "content": [_make_paragraph(item)],
            }
            for item in items
        ],
    }


def _build_adf_description(user_story: str, criteria: list[str]) -> dict:
    """Construye el documento ADF completo para la descripción del issue.

    Estructura:
        heading("Historia de Usuario")
        paragraph(user_story)
        heading("Criterios de Aceptación")
        bulletList(criteria)

    Args:
        user_story: Texto de la historia de usuario.
        criteria:   Lista de strings con los criterios de aceptación.

    Returns:
        Dict ADF doc listo para Jira API v3.
    """
    return {
        "type": "doc",
        "version": 1,
        "content": [
            _make_heading("Historia de Usuario"),
            _make_paragraph(user_story),
            _make_heading("Criterios de Aceptación"),
            _make_bullet_list(criteria),
        ],
    }


def to_jira_payload(
    spec: dict,
    project_key: str = "PROA",
    clasificacion_id: str = "",
    epic_key: str = "",
) -> dict:
    """Convierte un spec dict en un payload Jira API v3 con ADF.

    Args:
        spec:             Dict con claves ``title``, ``user_story``,
                          ``criteria``.
        project_key:      Clave del proyecto Jira (default: ``"PROA"``).
        clasificacion_id: ID de la opción "Clasificación Historia".
                          Si se omite, el campo no se incluye en el payload.
        epic_key:         Clave de la épica padre (ej: ``"PROA-260550"``).
                          Si se omite, el issue no queda vinculado a ninguna
                          épica.

    Returns:
        Dict listo para POST /rest/api/3/issue.
    """
    fields: dict = {
        "project": {"key": project_key},
        "summary": spec["title"],
        "description": _build_adf_description(
            spec["user_story"],
            spec["criteria"],
        ),
        "issuetype": {"id": _ISSUETYPE_ID},
    }
    if clasificacion_id:
        fields["customfield_10085"] = {"id": clasificacion_id}
    if epic_key:
        fields["parent"] = {"key": epic_key}
        fields["customfield_10014"] = epic_key
    return {"fields": fields}
