"""
test_formatter.py
─────────────────
Tests para format_stories() (src/specgen/formatter.py).

Escenarios del spec:
  - Format valid story → YAML frontmatter + Markdown con template correcto
  - Missing required fields → ValidationError / ValueError
"""

import pytest
from src.specgen.formatter import format_stories


VALID_STORY = {
    "title": "Login con OAuth",
    "role": "usuario registrado",
    "action": "iniciar sesión con mi cuenta de Google",
    "benefit": "no tener que recordar otra contraseña",
    "acceptance_criteria": [
        "El botón de Google aparece en la pantalla de login",
        "Al hacer click se redirige al flujo OAuth de Google",
        "Al volver se crea la sesión del usuario",
    ],
}


# ── Escenario 1: Format valid story ──────────────────────────────────────────

def test_format_valid_story_returns_list_with_one_tuple():
    """format_stories() con una historia válida retorna lista con un tuple."""
    result = format_stories([VALID_STORY])
    assert len(result) == 1
    filename, content = result[0]
    assert isinstance(filename, str)
    assert isinstance(content, str)


def test_format_valid_story_filename_has_correct_prefix_and_slug():
    """El filename debe seguir el patrón us-001-{slug}.md."""
    result = format_stories([VALID_STORY])
    filename, _ = result[0]
    assert filename.startswith("us-001-")
    assert filename.endswith(".md")
    # El slug de "Login con OAuth" debería contener "login-con-oauth"
    assert "login" in filename
    assert "oauth" in filename


def test_format_valid_story_content_has_yaml_frontmatter():
    """Contenido debe comenzar con YAML frontmatter: title, type, priority."""
    result = format_stories([VALID_STORY])
    _, content = result[0]
    assert content.startswith("---\n")
    assert 'title: "Login con OAuth"' in content
    assert "type: user-story" in content
    assert "priority: medium" in content


def test_format_valid_story_content_has_user_story_template():
    """Contenido debe incluir 'Como [rol] quiero [acción] para [beneficio]'."""
    result = format_stories([VALID_STORY])
    _, content = result[0]
    assert "## Historia de Usuario" in content
    assert "Como usuario registrado" in content
    assert "quiero iniciar sesión con mi cuenta de Google" in content
    assert "para no tener que recordar otra contraseña" in content


def test_format_valid_story_content_has_acceptance_criteria():
    """El contenido debe incluir criterios de aceptación como checkboxes."""
    result = format_stories([VALID_STORY])
    _, content = result[0]
    assert "## Criterios de Aceptación" in content
    assert (
        "- [ ] El botón de Google aparece en la pantalla de login"
        in content
    )
    assert (
        "- [ ] Al hacer click se redirige al flujo OAuth de Google"
        in content
    )
    assert "- [ ] Al volver se crea la sesión del usuario" in content


def test_format_multiple_stories_returns_correct_count():
    """format_stories() con N historias retorna N tuples."""
    story2 = {
        "title": "Perfil de usuario",
        "role": "usuario autenticado",
        "action": "editar mi perfil",
        "benefit": "mantener mis datos actualizados",
        "acceptance_criteria": [
            "Hay un botón Editar",
            "Los cambios se guardan",
            "Se muestra confirmación",
        ],
    }
    result = format_stories([VALID_STORY, story2])
    assert len(result) == 2
    # Los filenames deben ser distintos y numerados
    filename1, _ = result[0]
    filename2, _ = result[1]
    assert "001" in filename1
    assert "002" in filename2


# ── Escenario 2: Missing required fields ─────────────────────────────────────

def test_format_story_missing_title_raises_value_error():
    """Una historia sin 'title' debe lanzar ValueError."""
    bad_story = {k: v for k, v in VALID_STORY.items() if k != "title"}
    with pytest.raises(ValueError, match="title"):
        format_stories([bad_story])


def test_format_story_missing_acceptance_criteria_raises_value_error():
    """Historia sin 'acceptance_criteria' debe lanzar ValueError."""
    bad_story = {
        k: v for k, v in VALID_STORY.items() if k != "acceptance_criteria"
    }
    with pytest.raises(ValueError, match="acceptance_criteria"):
        format_stories([bad_story])


def test_format_story_empty_acceptance_criteria_raises_value_error():
    """Una historia con 'acceptance_criteria' vacío debe lanzar ValueError."""
    bad_story = {**VALID_STORY, "acceptance_criteria": []}
    with pytest.raises(ValueError, match="acceptance_criteria"):
        format_stories([bad_story])


# ── Escenario 3: Missing optional fields default gracefully ──────────────────

def test_format_story_missing_role_uses_default():
    """Historia sin 'role' no lanza — usa valor por defecto."""
    story = {k: v for k, v in VALID_STORY.items() if k != "role"}
    result = format_stories([story])
    assert len(result) == 1
    _, content = result[0]
    assert "Como usuario" in content


def test_format_story_missing_action_uses_default():
    """Historia sin 'action' no lanza — usa valor por defecto."""
    story = {k: v for k, v in VALID_STORY.items() if k != "action"}
    result = format_stories([story])
    assert len(result) == 1
    _, content = result[0]
    assert "quiero realizar una acción" in content


def test_format_story_missing_benefit_uses_default():
    """Historia sin 'benefit' no lanza — usa valor por defecto."""
    story = {k: v for k, v in VALID_STORY.items() if k != "benefit"}
    result = format_stories([story])
    assert len(result) == 1
    _, content = result[0]
    assert "para obtener un beneficio" in content
