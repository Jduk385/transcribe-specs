"""
test_mapper.py
──────────────
Tests para to_jira_payload() (src/jira_publisher/mapper.py).

Escenarios del spec:
  - Payload contiene project.key correcto
  - issuetype.id es "10011"
  - summary viene del campo title
  - description es ADF con heading "Historia de Usuario" + párrafo
  - description contiene heading "Criterios de Aceptación" + bulletList
  - Criterios vacíos → bulletList vacío (o sin listItems)
  - project_key custom es respetado
  - epic_key presente → payload incluye parent y customfield_10014
  - epic_key ausente → payload NO incluye parent ni customfield_10014
"""

from src.jira_publisher.mapper import to_jira_payload

SAMPLE_SPEC = {
    "title": "Autenticación de Usuarios",
    "user_story": (
        "Como usuario registrado quiero iniciar sesión con OAuth "
        "para no recordar contraseñas."
    ),
    "criteria": [
        "Botón de login visible en la pantalla principal",
        "Flujo OAuth completo con Google",
        "Sesión creada correctamente",
    ],
}


# ── Escenario 1: Estructura base del payload ─────────────────────────────────

def test_mapper_project_key_default():
    """Sin project_key, usa 'PROA'."""
    payload = to_jira_payload(SAMPLE_SPEC)

    assert payload["fields"]["project"]["key"] == "PROA"


def test_mapper_issuetype_id():
    """issuetype.id siempre es '10011'."""
    payload = to_jira_payload(SAMPLE_SPEC)

    assert payload["fields"]["issuetype"]["id"] == "10011"


def test_mapper_summary_from_title():
    """summary viene del campo title del spec."""
    payload = to_jira_payload(SAMPLE_SPEC)

    assert payload["fields"]["summary"] == "Autenticación de Usuarios"


# ── Escenario 2: Descripción ADF ─────────────────────────────────────────────

def test_mapper_description_is_adf_doc():
    """description es un nodo ADF doc con version 1."""
    payload = to_jira_payload(SAMPLE_SPEC)
    desc = payload["fields"]["description"]

    assert desc["type"] == "doc"
    assert desc["version"] == 1
    assert "content" in desc


def test_mapper_description_has_user_story_heading():
    """description ADF contiene heading 'Historia de Usuario'."""
    payload = to_jira_payload(SAMPLE_SPEC)
    content = payload["fields"]["description"]["content"]

    headings = [
        node for node in content
        if node["type"] == "heading"
        and node["content"][0]["text"] == "Historia de Usuario"
    ]
    assert len(headings) == 1
    assert headings[0]["attrs"]["level"] == 2


def test_mapper_description_has_user_story_paragraph():
    """description ADF contiene el texto de la historia como párrafo."""
    payload = to_jira_payload(SAMPLE_SPEC)
    content = payload["fields"]["description"]["content"]

    paragraphs = [
        node for node in content
        if node["type"] == "paragraph"
        and "OAuth" in node["content"][0]["text"]
    ]
    assert len(paragraphs) == 1


def test_mapper_description_has_criteria_heading():
    """description ADF contiene heading 'Criterios de Aceptación'."""
    payload = to_jira_payload(SAMPLE_SPEC)
    content = payload["fields"]["description"]["content"]

    headings = [
        node for node in content
        if node["type"] == "heading"
        and node["content"][0]["text"] == "Criterios de Aceptación"
    ]
    assert len(headings) == 1


def test_mapper_description_has_bullet_list_with_criteria():
    """description ADF contiene bulletList con todos los criterios."""
    payload = to_jira_payload(SAMPLE_SPEC)
    content = payload["fields"]["description"]["content"]

    bullet_lists = [node for node in content if node["type"] == "bulletList"]
    assert len(bullet_lists) == 1

    items = bullet_lists[0]["content"]
    assert len(items) == 3

    texts = [
        item["content"][0]["content"][0]["text"]
        for item in items
    ]
    assert "Botón de login visible en la pantalla principal" in texts
    assert "Sesión creada correctamente" in texts


# ── Escenario 3: project_key custom ──────────────────────────────────────────

def test_mapper_custom_project_key():
    """project_key custom es respetado en el payload."""
    payload = to_jira_payload(SAMPLE_SPEC, project_key="XYZ")

    assert payload["fields"]["project"]["key"] == "XYZ"


# ── Escenario 4: Criterios vacíos ────────────────────────────────────────────

def test_mapper_empty_criteria_produces_empty_bullet_list():
    """Spec sin criterios genera bulletList con lista vacía de items."""
    spec = {
        "title": "Historia Mínima",
        "user_story": "Como alguien quiero algo para algo.",
        "criteria": [],
    }
    payload = to_jira_payload(spec)
    content = payload["fields"]["description"]["content"]

    bullet_lists = [node for node in content if node["type"] == "bulletList"]
    assert len(bullet_lists) == 1
    assert bullet_lists[0]["content"] == []


# ── Escenario 5: Epic link ────────────────────────────────────────────────────

def test_mapper_epic_key_sets_parent_and_customfield():
    """epic_key presente → payload incluye parent y customfield_10014."""
    payload = to_jira_payload(SAMPLE_SPEC, epic_key="PROA-260550")

    assert payload["fields"]["parent"] == {"key": "PROA-260550"}
    assert payload["fields"]["customfield_10014"] == "PROA-260550"


def test_mapper_no_epic_key_omits_parent_and_customfield():
    """epic_key ausente → payload NO incluye parent ni customfield_10014."""
    payload = to_jira_payload(SAMPLE_SPEC)

    assert "parent" not in payload["fields"]
    assert "customfield_10014" not in payload["fields"]
