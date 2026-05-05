"""
test_reader.py
──────────────
Tests para parse_spec() (src/jira_publisher/reader.py).

Escenarios del spec:
  - Archivo .md válido → devuelve dict con title, user_story, criteria
  - Sin frontmatter YAML → ValueError
  - Sin sección "Historia de Usuario" → ValueError
  - Sin sección "Criterios de Aceptación" → ValueError
  - Criterios vacíos (ningún bullet) → lista vacía
  - Criterio marcado [x] (ya completado) → incluido en la lista
"""

import pytest
from src.jira_publisher.reader import parse_spec

VALID_MD = """\
---
title: "Autenticación de Usuarios"
type: user-story
priority: medium
---

## Historia de Usuario

Como usuario registrado quiero iniciar sesión con OAuth
para no recordar contraseñas.

## Criterios de Aceptación

- [ ] Botón de login visible en la pantalla principal
- [ ] Flujo OAuth completo con Google
- [x] Sesión creada correctamente
"""

# ── Escenario 1: Archivo válido ──────────────────────────────────────────────


def test_parse_spec_returns_title(tmp_path):
    """Un .md válido devuelve el título correcto."""
    md = tmp_path / "story.md"
    md.write_text(VALID_MD, encoding="utf-8")

    result = parse_spec(str(md))

    assert result["title"] == "Autenticación de Usuarios"


def test_parse_spec_returns_user_story(tmp_path):
    """Un .md válido devuelve la historia de usuario."""
    md = tmp_path / "story.md"
    md.write_text(VALID_MD, encoding="utf-8")

    result = parse_spec(str(md))

    assert "Como usuario registrado" in result["user_story"]
    assert "OAuth" in result["user_story"]


def test_parse_spec_returns_all_criteria(tmp_path):
    """Un .md válido devuelve todos los criterios (incluyendo [x])."""
    md = tmp_path / "story.md"
    md.write_text(VALID_MD, encoding="utf-8")

    result = parse_spec(str(md))

    assert len(result["criteria"]) == 3
    assert "Botón de login visible en la pantalla principal" in (
        result["criteria"]
    )
    assert "Sesión creada correctamente" in result["criteria"]


# ── Escenario 2: Sin frontmatter ─────────────────────────────────────────────

def test_parse_spec_missing_frontmatter_raises(tmp_path):
    """Un .md sin bloque --- YAML lanza ValueError."""
    md = tmp_path / "no_front.md"
    md.write_text(
        "## Historia de Usuario\n\nAlgo.\n\n"
        "## Criterios de Aceptación\n\n- [ ] Algo\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="frontmatter|YAML|título|title"):
        parse_spec(str(md))


# ── Escenario 3: Sin "Historia de Usuario" ───────────────────────────────────

def test_parse_spec_missing_user_story_section_raises(tmp_path):
    """Un .md sin sección 'Historia de Usuario' lanza ValueError."""
    md = tmp_path / "no_story.md"
    content = """\
---
title: "Sin historia"
---

## Criterios de Aceptación

- [ ] Algo
"""
    md.write_text(content, encoding="utf-8")

    with pytest.raises(ValueError, match="Historia de Usuario"):
        parse_spec(str(md))


# ── Escenario 4: Sin "Criterios de Aceptación" ───────────────────────────────

def test_parse_spec_missing_criteria_section_raises(tmp_path):
    """Un .md sin sección 'Criterios de Aceptación' lanza ValueError."""
    md = tmp_path / "no_criteria.md"
    content = """\
---
title: "Sin criterios"
---

## Historia de Usuario

Como alguien quiero algo para algo.
"""
    md.write_text(content, encoding="utf-8")

    with pytest.raises(ValueError, match="Criterios de Aceptación"):
        parse_spec(str(md))


# ── Escenario 5: Criterios vacíos ────────────────────────────────────────────

def test_parse_spec_empty_criteria_returns_empty_list(tmp_path):
    """Un .md con criterios pero sin bullets devuelve lista vacía."""
    md = tmp_path / "empty_criteria.md"
    content = """\
---
title: "Sin bullets"
---

## Historia de Usuario

Como alguien quiero algo para algo.

## Criterios de Aceptación

No hay criterios listados todavía.
"""
    md.write_text(content, encoding="utf-8")

    result = parse_spec(str(md))

    assert result["criteria"] == []


# ── Escenario 6: Título sin comillas ─────────────────────────────────────────

def test_parse_spec_title_without_quotes(tmp_path):
    """Título sin comillas en YAML también debe extraerse."""
    md = tmp_path / "no_quotes.md"
    content = """\
---
title: Título sin comillas
type: user-story
---

## Historia de Usuario

Como usuario quiero algo para algo.

## Criterios de Aceptación

- [ ] Criterio básico
"""
    md.write_text(content, encoding="utf-8")

    result = parse_spec(str(md))

    assert result["title"] == "Título sin comillas"
