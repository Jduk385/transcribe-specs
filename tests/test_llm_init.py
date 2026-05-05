"""
test_llm_init.py
────────────────
Tests para la factory get_provider() (src/specgen/llm/__init__.py).
"""

import os
from unittest.mock import patch


def test_get_provider_returns_github_models_provider():
    """get_provider() debe retornar un GitHubModelsProvider por defecto."""
    from src.specgen.llm.github_models import GitHubModelsProvider

    with patch.dict(os.environ, {"GITHUB_TOKEN": "test-token"}):
        from src.specgen.llm import get_provider
        provider = get_provider()
        assert isinstance(provider, GitHubModelsProvider)


def test_get_provider_default_model_is_gpt54():
    """get_provider() sin argumentos usa DEFAULT_MODEL (gpt-5)."""
    with patch.dict(os.environ, {"GITHUB_TOKEN": "test-token"}):
        from src.specgen.llm import get_provider, DEFAULT_MODEL
        provider = get_provider()
        assert provider.model == DEFAULT_MODEL
        assert provider.model == "gpt-5"


def test_get_provider_custom_model():
    """get_provider(model='gemini-2.5-pro') pasa el modelo al provider."""
    with patch.dict(os.environ, {"GITHUB_TOKEN": "test-token"}):
        from src.specgen.llm import get_provider
        provider = get_provider(model="gemini-2.5-pro")
        assert provider.model == "gemini-2.5-pro"
