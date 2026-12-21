"""
github_models.py
────────────────
Proveedor de LLM usando GitHub Models (OpenAI SDK con base_url override).
"""

import json
import os

from openai import APIStatusError, OpenAI

from src.specgen.llm.base import LLMProvider

_BASE_URL = "https://models.github.ai/inference"

_SYSTEM_PROMPT = (
    "Eres un analista ágil experto en redacción de historias de usuario.\n"
    "Analiza el siguiente transcript y extrae TODAS las funcionalidades o "
    "requerimientos distintos mencionados.\n"
    "Responde ÚNICAMENTE con un objeto JSON válido con la clave \"stories\" "
    "que contenga una lista de objetos.\n"
    "Cada objeto debe tener exactamente estas claves:\n"
    "- \"title\": nombre corto de la historia (string)\n"
    "- \"role\": rol del usuario (string)\n"
    "- \"action\": qué quiere hacer el usuario (string)\n"
    "- \"benefit\": por qué / beneficio esperado (string)\n"
    "- \"acceptance_criteria\": lista de al menos 3 criterios de aceptación "
    "concretos y verificables (list[str])\n"
    "\n"
    "Usa español para todos los textos.\n"
)


class GitHubModelsProvider(LLMProvider):
    """Proveedor que apunta a GitHub Models via OpenAI SDK.

    Args:
        model: Identificador del modelo (default: DEFAULT_MODEL).

    Raises:
        EnvironmentError: Si GITHUB_TOKEN no está definido en el entorno.
    """

    def __init__(self, model: str = "GPT-5.4 mini") -> None:  # default via DEFAULT_MODEL en __init__.py
        token = os.environ.get("GITHUB_TOKEN")
        if not token:
            raise EnvironmentError(
                "[ERROR] GITHUB_TOKEN no encontrado en el entorno. "
                "Definí la variable de entorno antes de ejecutar specgen."
            )
        self.model = model
        self._client = OpenAI(base_url=_BASE_URL, api_key=token)

    def generate(self, transcript: str) -> list[dict]:
        """Llama al LLM y retorna historias de usuario estructuradas.

        Args:
            transcript: Texto plano de la transcripción.

        Returns:
            Lista de dicts con claves title, role, action, benefit,
            acceptance_criteria.

        Raises:
            RuntimeError: Si la API falla o la respuesta no es JSON válido.
        """
        try:
            response = self._client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": _SYSTEM_PROMPT},
                    {"role": "user", "content": transcript},
                ],
                response_format={"type": "json_object"},
            )
            raw = response.choices[0].message.content or ""
            data = json.loads(raw)
            stories = data.get("stories", [])
            if not isinstance(stories, list):
                raise ValueError(
                    "La respuesta del LLM no contiene una lista 'stories'."
                )
            return stories
        except APIStatusError as exc:
            if exc.status_code == 410:
                raise RuntimeError(
                    "[ERROR] GitHub Models fue retirado (HTTP 410). "
                    "Usá el proveedor 'copilot' o 'fallback'."
                ) from exc
            raise RuntimeError(
                f"[ERROR] Falla en la API del LLM: {exc}"
            ) from exc
        except (json.JSONDecodeError, KeyError, ValueError) as exc:
            raise RuntimeError(
                f"[ERROR] Respuesta del LLM malformada: {exc}"
            ) from exc
        except Exception as exc:
            raise RuntimeError(
                f"[ERROR] Falla en la API del LLM: {exc}"
            ) from exc

