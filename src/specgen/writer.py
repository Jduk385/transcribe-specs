"""
writer.py
─────────
Persiste las historias de usuario formateadas como archivos Markdown.

Uso:
    from src.specgen.writer import write_specs
    paths = write_specs(formatted_stories, output_dir="output/specs")
"""

import os


def write_specs(
    formatted: list[tuple[str, str]],
    output_dir: str = "output/specs",
) -> list[str]:
    """Escribe cada historia formateada como archivo .md en el directorio.

    Crea el directorio de salida si no existe.

    Args:
        formatted: Lista de tuples (filename, markdown_content).
        output_dir: Ruta al directorio de salida (se crea si no existe).

    Returns:
        Lista de rutas absolutas de los archivos escritos.
    """
    os.makedirs(output_dir, exist_ok=True)

    written: list[str] = []
    for filename, content in formatted:
        path = os.path.join(output_dir, filename)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        written.append(path)

    return written
