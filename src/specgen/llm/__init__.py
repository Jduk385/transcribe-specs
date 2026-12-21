"""
llm/__init__.py
──────────────
Factory para obtener un proveedor de LLM configurado.
"""

import os
import re

from src.specgen.llm.base import LLMProvider
from src.specgen.llm.copilot_cli import CopilotCLIProvider
from src.specgen.llm.github_models import GitHubModelsProvider

# Modelo por defecto: variable de entorno COPILOT_MODEL o None (default del CLI)
DEFAULT_MODEL = os.environ.get("COPILOT_MODEL") or None
DEFAULT_PROVIDER = "copilot"


class DeterministicFallbackProvider(LLMProvider):
    """Proveedor local determinista (sin LLM) para uso explícito."""

    def __init__(self, model: str | None = DEFAULT_MODEL) -> None:
        self.model = model

    def generate(self, transcript: str) -> list[dict]:
        cleaned = re.sub(r"\s+", " ", transcript).strip()
        title = "Fallback local: revisar transcripción"
        if cleaned:
            snippet = cleaned[:60].rstrip()
            if len(cleaned) > 60:
                snippet = f"{snippet}..."
            title = f"Fallback local: {snippet}"

        return [
            {
                "title": title,
                "role": "equipo de producto",
                "action": "revisar la transcripción y extraer requerimientos manualmente",
                "benefit": "mantener el pipeline funcionando sin un modelo disponible",
                "acceptance_criteria": [
                    "Se genera al menos una historia de usuario válida.",
                    "La historia incluye title, role, action, benefit y acceptance_criteria.",
                    "El contenido es determinista para la misma transcripción de entrada.",
                ],
            }
        ]


def get_provider(
    model: str | None = DEFAULT_MODEL,
    provider: str = DEFAULT_PROVIDER,
) -> LLMProvider:
    """Retorna un proveedor de LLM listo para usar.

    Args:
        model: Identificador del modelo (default: None = modelo del CLI).
        provider: Tipo de proveedor. Valores soportados:
            - "copilot": GitHub Copilot CLI (default, recomendado)
            - "github": GitHub Models (legacy, retirado)
            - "fallback": Fallback determinista local

    Returns:
        Instancia de LLMProvider configurada.
    """
    if provider == "fallback":
        return DeterministicFallbackProvider(model=model or "fallback")
    if provider == "github":
        return GitHubModelsProvider(model=model or "gpt-5")
    return CopilotCLIProvider(model=model)
