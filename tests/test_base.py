"""
test_base.py
────────────
Tests para LLMProvider ABC (src/specgen/llm/base.py).
"""

import pytest
from src.specgen.llm.base import LLMProvider


def test_llm_provider_cannot_be_instantiated_directly():
    """LLMProvider es ABC: instanciarlo directamente debe lanzar TypeError."""
    with pytest.raises(TypeError):
        LLMProvider()


def test_concrete_provider_without_generate_fails():
    """Subclase sin generate() también falla al instanciar."""
    class IncompleteProvider(LLMProvider):
        pass

    with pytest.raises(TypeError):
        IncompleteProvider()


def test_concrete_provider_with_generate_works():
    """Una subclase que implementa generate() debe poder instanciarse."""
    class ConcreteProvider(LLMProvider):
        def generate(self, transcript: str) -> list:
            return [{"title": "test"}]

    provider = ConcreteProvider()
    result = provider.generate("some transcript")
    assert result == [{"title": "test"}]
