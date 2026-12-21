# Estado del proveedor LLM — transcribe-specs

## Historia

### Problema original (Sept 2026)
- `transcribe-specs` usaba GitHub Models (`https://models.github.ai/inference`) como proveedor LLM.
- GitHub Models fue retirado: respondía HTTP 410 con `github_models_retirement_brownout`.
- No era problema de autenticación — el servicio simplemente ya no existe.

### Solución implementada
- **Proveedor actual**: GitHub Copilot CLI (modo programático)
- **Instalación**: `npm install -g @github/copilot` (v1.0.87)
- **Archivo**: `src/specgen/llm/copilot_cli.py`
- **Autenticación**: `GITHUB_TOKEN`, `GH_TOKEN`, o `COPILOT_GITHUB_TOKEN`
- **Modelo por defecto**: Claude Sonnet 4.5 (el default del CLI)

## Cómo funciona

```python
from src.specgen.llm import get_provider

# Provider por defecto ahora es Copilot CLI
provider = get_provider()
stories = provider.generate("transcript del equipo...")
```

El provider ejecuta:
```bash
copilot -p "prompt" -s --no-ask-user
```

## Tests

```bash
# Tests unitarios (mocked)
python -m pytest tests/test_copilot_cli.py tests/test_llm_init.py -v

# Test de integración real (requiere GITHUB_TOKEN)
python -m pytest tests/test_copilot_cli.py::test_generate_with_real_copilot_cli -v
```

## Providers disponibles

| Provider | Comando | Estado |
|----------|---------|--------|
| `copilot` (default) | `copilot -p "prompt" -s` | ✅ Activo |
| `github` (legacy) | OpenAI SDK → GitHub Models | ⚠️ Brownout/retirado |
| `fallback` | Generación determinista local | ✅ Disponible |

## Cambios recientes

- `src/specgen/llm/copilot_cli.py` — Nuevo proveedor Copilot CLI
- `src/specgen/llm/__init__.py` — Factory actualizado (default: copilot)
- `tests/test_copilot_cli.py` — Suite de tests completa
- `tests/test_llm_init.py` — Tests de factory actualizados

## Notas técnicas

- Copilot CLI es un agentic coding agent, no solo un chatbot
- El flag `-s` suprime metadata para output limpio
- `--no-ask-user` evita prompts interactivos (para automatización)
- Timeout de 120 segundos por llamada
- El parser extrae JSON de respuestas con ruido
