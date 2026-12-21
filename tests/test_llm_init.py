"""
test_llm_init.py
───────────────
Tests para la factory get_provider() (src/specgen/llm/__init__.py).
"""

import os
from unittest.mock import patch


def test_get_provider_returns_copilot_cli_provider():
    """get_provider() debe retornar un CopilotCLIProvider por defecto."""
    from src.specgen.llm.copilot_cli import CopilotCLIProvider

    with patch.dict(os.environ, {"GITHUB_TOKEN": "test-token"}):
        with patch("src.specgen.llm.copilot_cli._copilot_installed", return_value=True):
            from src.specgen.llm import get_provider
            provider = get_provider()
            assert isinstance(provider, CopilotCLIProvider)


def test_get_provider_default_model_is_none():
    """get_provider() sin argumentos usa DEFAULT_MODEL (None = default del CLI)."""
    with patch.dict(os.environ, {"GITHUB_TOKEN": "test-token"}):
        with patch("src.specgen.llm.copilot_cli._copilot_installed", return_value=True):
            from src.specgen.llm import get_provider, DEFAULT_MODEL
            provider = get_provider()
            assert provider.model == DEFAULT_MODEL
            assert provider.model is None


def test_get_provider_custom_model():
    """get_provider(model='claude-sonnet-4') pasa el modelo al provider."""
    with patch.dict(os.environ, {"GITHUB_TOKEN": "test-token"}):
        with patch("src.specgen.llm.copilot_cli._copilot_installed", return_value=True):
            from src.specgen.llm import get_provider
            provider = get_provider(model="claude-sonnet-4")
            assert provider.model == "claude-sonnet-4"


def test_get_provider_accepts_fallback_mode():
    """get_provider(..., provider='fallback') retorna el proveedor local."""
    with patch.dict(os.environ, {"GITHUB_TOKEN": "test-token"}):
        from src.specgen.llm import get_provider
        provider = get_provider(provider="fallback")
        assert provider.__class__.__name__ == "DeterministicFallbackProvider"


def test_get_provider_accepts_github_mode():
    """get_provider(..., provider='github') retorna el proveedor legacy."""
    from src.specgen.llm.github_models import GitHubModelsProvider

    with patch.dict(os.environ, {"GITHUB_TOKEN": "test-token"}):
        from src.specgen.llm import get_provider
        provider = get_provider(provider="github")
        assert isinstance(provider, GitHubModelsProvider)
