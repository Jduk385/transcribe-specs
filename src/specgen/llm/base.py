"""
base.py
───────
Contrato base (ABC) para proveedores de LLM.
"""

from abc import ABC, abstractmethod


class LLMProvider(ABC):
    """Interfaz abstracta para proveedores de LLM.

    Toda implementación concreta debe definir :meth:`generate`.
    """

    @abstractmethod
    def generate(self, transcript: str) -> list[dict]:
        """Analiza un transcript y retorna una lista de historias de usuario.

        Args:
            transcript: Texto plano de la transcripción.

        Returns:
            Lista de dicts con claves: title, role, action, benefit,
            acceptance_criteria (list[str]).
        """
