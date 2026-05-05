"""
test_writer.py
──────────────
Tests para write_specs() (src/specgen/writer.py).

Escenarios del spec:
  - Write multiple stories → crea un .md por historia con el contenido correcto
  - Output directory does not exist → lo crea antes de guardar
"""

import os
from src.specgen.writer import write_specs


FORMATTED_STORIES = [
    (
        "us-001-login-con-oauth.md",
        (
            '---\n'
            'title: "Login con OAuth"\n'
            'type: user-story\n'
            'priority: medium\n'
            '---\n'
            '\n'
            '## Historia de Usuario\n'
            '\n'
            'Como usuario quiero login para beneficio.\n'
            '\n'
            '## Criterios de Aceptación\n'
            '\n'
            '- [ ] Criterio 1\n'
        ),
    ),
    (
        "us-002-perfil-de-usuario.md",
        (
            '---\n'
            'title: "Perfil de usuario"\n'
            'type: user-story\n'
            'priority: medium\n'
            '---\n'
            '\n'
            '## Historia de Usuario\n'
            '\n'
            'Como admin quiero editar perfil para mantener datos.\n'
            '\n'
            '## Criterios de Aceptación\n'
            '\n'
            '- [ ] Criterio A\n'
        ),
    ),
]


# ── Escenario 1: Write multiple stories ──────────────────────────────────────

def test_write_specs_creates_one_file_per_story(tmp_path):
    """write_specs() debe crear exactamente un archivo por historia."""
    output_dir = str(tmp_path / "specs")
    paths = write_specs(FORMATTED_STORIES, output_dir=output_dir)
    assert len(paths) == 2


def test_write_specs_files_have_correct_names(tmp_path):
    """Los archivos creados deben tener los nombres definidos en los tuples."""
    output_dir = str(tmp_path / "specs")
    paths = write_specs(FORMATTED_STORIES, output_dir=output_dir)
    filenames = [os.path.basename(p) for p in paths]
    assert "us-001-login-con-oauth.md" in filenames
    assert "us-002-perfil-de-usuario.md" in filenames


def test_write_specs_files_have_correct_content(tmp_path):
    """El contenido de cada archivo debe coincidir con el markdown generado."""
    output_dir = str(tmp_path / "specs")
    paths = write_specs(FORMATTED_STORIES, output_dir=output_dir)
    # Verificar primer archivo
    with open(paths[0], encoding="utf-8") as f:
        content = f.read()
    assert 'title: "Login con OAuth"' in content
    assert "## Historia de Usuario" in content
    assert "- [ ] Criterio 1" in content


def test_write_specs_returns_list_of_written_paths(tmp_path):
    """write_specs() debe retornar la lista de rutas escritas."""
    output_dir = str(tmp_path / "specs")
    paths = write_specs(FORMATTED_STORIES, output_dir=output_dir)
    for path in paths:
        assert os.path.isfile(path), f"El archivo {path} no existe"


# ── Escenario 2: Output directory does not exist ─────────────────────────────

def test_write_specs_creates_output_dir_if_missing(tmp_path):
    """Si el directorio de salida no existe, write_specs() debe crearlo."""
    output_dir = str(tmp_path / "new" / "nested" / "specs")
    assert not os.path.exists(output_dir)
    write_specs(FORMATTED_STORIES, output_dir=output_dir)
    assert os.path.isdir(output_dir)


def test_write_specs_works_with_existing_output_dir(tmp_path):
    """write_specs() no debe fallar si el directorio ya existe."""
    output_dir = str(tmp_path / "specs")
    os.makedirs(output_dir)  # ya existe
    paths = write_specs(FORMATTED_STORIES, output_dir=output_dir)
    assert len(paths) == 2
