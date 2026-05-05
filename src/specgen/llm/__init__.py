"""
llm/__init__.py
───────────────
Factory para obtener un proveedor de LLM configurado.
"""

from src.specgen.llm.base import LLMProvider
from src.specgen.llm.github_models import GitHubModelsProvider

DEFAULT_MODEL = "gpt-5"


def get_provider(model: str = DEFAULT_MODEL) -> LLMProvider:
    """Retorna un proveedor de LLM listo para usar.

    Args:
        model: Identificador del modelo (default: DEFAULT_MODEL).

    Returns:
        Instancia de LLMProvider configurada.
    """
    return GitHubModelsProvider(model=model)
