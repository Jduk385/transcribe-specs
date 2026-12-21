# TODO — transcribe-specs

## Completado ✅

- [x] Investigar alternativas a GitHub Models
- [x] Instalar GitHub Copilot CLI
- [x] Crear provider `copilot_cli.py`
- [x] Actualizar factory `__init__.py`
- [x] Agregar variable `COPILOT_MODEL`
- [x] Crear tests unitarios
- [x] Actualizar tests existentes
- [x] Documentar en `.env.example`
- [x] Actualizar `GITHUB_MODELS_NOTAS.md`
- [x] Probar pipeline completo

## Pendiente 🔲

- [ ] Commitear cambios
- [ ] Probar con transcripciones reales del proyecto
- [ ] Configurar Jira (si aplica)
- [ ] Agregar más modelos (cuando organización libere)
- [ ] Integration test con video real

## Cómo retomar mañana

```bash
# 1. Activar entorno
conda activate transcribe-specs

# 2. Verificar configuración
cat .env  # Debe tener GITHUB_TOKEN y COPILOT_MODEL=auto

# 3. Ejecutar specgen
PYTHONPATH=. python src/specgen/specgen.py \
  --input output/transcriptions/sample_transcript.txt \
  --output output/specs

# 4. Ver resultados
ls output/specs/

# 5. Ejecutar tests
PYTHONPATH=. python -m pytest tests/ -v
```

## Archivos modificados hoy

| Archivo | Acción |
|---------|--------|
| `src/specgen/llm/copilot_cli.py` | CREADO |
| `src/specgen/llm/__init__.py` | MODIFICADO |
| `tests/test_copilot_cli.py` | CREADO |
| `tests/test_llm_init.py` | MODIFICADO |
| `tests/test_specgen_cli.py` | CORREGIDO |
| `.env.example` | CREADO |
| `.env` | MODIFICADO (COPILOT_MODEL=auto) |
| `GITHUB_MODELS_NOTAS.md` | ACTUALIZADO |
| `SESSION_2026-09-21.md` | CREADO |
