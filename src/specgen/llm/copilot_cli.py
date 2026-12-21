"""
copilot_cli.py
──────────────
Proveedor de LLM usando GitHub Copilot CLI (modo programático).
"""

import json
import os
import re
import subprocess as _subprocess

from src.specgen.llm.base import LLMProvider

# Import real TimeoutExpired for exception handling (survives mocking)
_TimeoutExpired = _subprocess.TimeoutExpired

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


class CopilotCLIProvider(LLMProvider):
    """Proveedor que invoca GitHub Copilot CLI en modo programático.

    Requiere:
        - GitHub Copilot CLI instalado globalmente (npm install -g @github/copilot)
        - Token de autenticación: GITHUB_TOKEN, GH_TOKEN, o COPILOT_GITHUB_TOKEN

    Args:
        model: Identificador del modelo (default: None = usa el default del CLI).

    Raises:
        EnvironmentError: Si no hay token de autenticación disponible.
        RuntimeError: Si Copilot CLI no está instalado.
    """

    def __init__(self, model: str | None = None) -> None:
        # Verificar que copilot CLI está disponible
        if not _copilot_installed():
            raise RuntimeError(
                "[ERROR] GitHub Copilot CLI no encontrado. "
                "Instalalo con: npm install -g @github/copilot"
            )

        # Verificar token de autenticación
        token = (
            os.environ.get("COPILOT_GITHUB_TOKEN")
            or os.environ.get("GH_TOKEN")
            or os.environ.get("GITHUB_TOKEN")
        )
        if not token:
            raise EnvironmentError(
                "[ERROR] No se encontró token de autenticación. "
                "Definí COPILOT_GITHUB_TOKEN, GH_TOKEN o GITHUB_TOKEN."
            )

        self.model = model

    def generate(self, transcript: str) -> list[dict]:
        """Llama a Copilot CLI y retorna historias de usuario estructuradas.

        Args:
            transcript: Texto plano de la transcripción.

        Returns:
            Lista de dicts con claves title, role, action, benefit,
            acceptance_criteria.

        Raises:
            RuntimeError: Si la llamada falla o la respuesta no es JSON válido.
        """
        prompt = _build_prompt(transcript)

        try:
            cmd = ["copilot", "-p", prompt, "-s", "--no-ask-user"]
            if self.model:
                cmd.extend(["--model", self.model])

            result = _subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=120,
                env=os.environ.copy(),
            )

            if result.returncode != 0:
                raise RuntimeError(
                    f"[ERROR] Copilot CLI falló (exit {result.returncode}): "
                    f"{result.stderr.strip()}"
                )

            raw = result.stdout.strip()
            if not raw:
                raise RuntimeError(
                    "[ERROR] Copilot CLI retornó output vacío."
                )

            # Copilot puede devolver texto antes/después del JSON
            # Buscamos el bloque JSON más grande en la respuesta
            json_str = _extract_json(raw)
            data = json.loads(json_str)

            stories = data.get("stories", [])
            if not isinstance(stories, list):
                raise ValueError(
                    "La respuesta del LLM no contiene una lista 'stories'."
                )
            return stories

        except _TimeoutExpired:
            raise RuntimeError(
                "[ERROR] Copilot CLI excedió el timeout de 120 segundos."
            )
        except (json.JSONDecodeError, KeyError, ValueError) as exc:
            raise RuntimeError(
                f"[ERROR] Respuesta del LLM malformada: {exc}"
            ) from exc


def _copilot_installed() -> bool:
    """Verifica si copilot CLI está instalado y accesible."""
    try:
        result = _subprocess.run(
            ["copilot", "--version"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        return result.returncode == 0
    except (FileNotFoundError, _TimeoutExpired):
        return False


def _build_prompt(transcript: str) -> str:
    """Construye el prompt completo con system prompt + transcript."""
    return f"{_SYSTEM_PROMPT}\n---\nTranscript:\n{transcript}"


def _extract_json(text: str) -> str:
    """Extrae el primer objeto JSON válido de un texto con posible ruido.

    Copilot CLI a veces agrega texto explicativo antes o después del JSON.
    Prueba cada '{' como inicio con json.JSONDecoder.raw_decode, sin límite
    de anidación. Si no encuentra ninguno, retorna el texto completo.
    """
    decoder = json.JSONDecoder()
    for match in re.finditer(r"\{", text):
        try:
            _, end = decoder.raw_decode(text, match.start())
        except json.JSONDecodeError:
            continue
        return text[match.start():end]
    return text.strip()
