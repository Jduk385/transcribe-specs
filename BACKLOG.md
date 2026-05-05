# Backlog — transcribe-specs

Mejoras identificadas durante el desarrollo. Ordenadas por prioridad.

> **Nota:** Cuando el proyecto tenga repo en GitHub, cada ítem se migra a un Issue con label `enhancement` y este archivo se elimina.

---

## 🔴 Alta prioridad

### ~~B-011 — Upsert de HUs en Jira (actualizar si ya existe, crear si no)~~ ✅ IMPLEMENTADO
**Implementado:** 2026-04-16 — cambio `jira-upsert` (SDD PASS, 39/39 tests)  
**Archivos:** `src/jira_publisher/client.py`, `src/jira_publisher/publisher.py`

---

### ✅ B-001 — Confirmación visible tras publicar en Jira
**Origen:** WARNING detectado en verify de `cli-tui`  
**Contexto:** Después de que el usuario publica specs en Jira, `_handle_jira()` en `app.py` no muestra ningún resultado. El usuario no sabe cuántos issues se crearon ni si hubo errores.  
**Mejora esperada:**
```
[OK] 3 issues creados, 0 errores.
  ✓ PROA-261065 ← us-001-integracion-con-la-api-de-pagos.md
  ✓ PROA-261066 ← us-002-checkout.md
```
**Implementado en:** `jira-confirm` — `app._handle_jira()` captura resultados y llama `_print_jira_summary()`. `runner.run_pipeline()` ídem.

---

### B-002 — Interfaz web (Streamlit) para usuarios no técnicos
**Origen:** Decisión de diseño desde el inicio del proyecto  
**Contexto:** El TUI actual es un MVP para demostración. El objetivo final es una UI web desplegada en servidor para que personas no técnicas usen el pipeline completo.  
**Mejora esperada:** Reemplazar o complementar `src/cli/` con `src/webapp/` usando Streamlit — upload de video, visualización de specs generadas, selección y publicación en Jira desde el browser.

---

## 🟡 Media prioridad

### B-003 — Soporte para múltiples idiomas en la generación de specs
**Origen:** Observación durante pruebas  
**Contexto:** El LLM genera las Historias de Usuario siempre en español. Si el video está en otro idioma o el equipo trabaja en inglés, no hay forma de configurarlo.  
**Mejora esperada:** Variable de entorno `SPECGEN_LANGUAGE=es|en` que ajuste el prompt del LLM.

---

### ✅ B-004 — Evitar publicar specs duplicadas en Jira
**Origen:** Observación durante pruebas  
**Contexto:** Si el usuario corre "Publicar Jira" dos veces sobre el mismo directorio, crea issues duplicados. No hay control de idempotencia.  
**Mejora esperada:** Registrar en un archivo `.published` (o en el frontmatter del `.md`) los issues ya creados y saltarlos en ejecuciones posteriores.  
**Implementado en:** `jira-upsert` — `client.py` + `publisher.py` con upsert via `search_by_summary()` + `update_issue()`

---

### B-005 — Test multi-video explícito para `run_pipeline()`
**Origen:** SUGGESTION del verify de `cli-tui`  
**Contexto:** El test actual de `run_pipeline` verifica el encadenamiento con un solo video. No hay test que pruebe que el pipeline procesa correctamente N videos en secuencia.  
**Mejora esperada:** Agregar test con 2-3 videos mockeados y verificar que cada uno genera su transcripción y sus specs correspondientes.

---

### B-006 — Retorno explícito al menú tras estados vacíos
**Origen:** WARNING detectado en verify de `cli-tui`  
**Contexto:** Cuando no hay videos, transcripciones o specs disponibles, el sistema imprime un mensaje pero los tests no verifican explícitamente que el control regresa al menú de pasos. Solo está probado de forma estructural.  
**Mejora esperada:** Tests de comportamiento que afirmen el retorno al loop del menú con un mock del `while True`.

---

## 🟢 Baja prioridad

### B-007 — Cobertura de tests con `pytest-cov`
**Origen:** WARNING en múltiples verify reports  
**Contexto:** El proyecto no tiene `pytest-cov` instalado. No se puede medir cobertura por archivo ni detectar líneas sin cubrir.  
**Mejora esperada:** Agregar `pytest-cov` a `requirements.txt` y configurar un threshold mínimo (ej: 80%) en `pytest.ini`.

---

### B-008 — Indicador de progreso durante la transcripción
**Origen:** Observación de UX durante pruebas  
**Contexto:** La transcripción con Whisper puede tardar varios minutos. El TUI no muestra ningún progreso — el usuario no sabe si el proceso está corriendo o colgado.  
**Mejora esperada:** Barra de progreso o spinner usando `rich` o `tqdm` mientras Whisper procesa el audio.

---

### B-009 — Configuración del modelo Whisper desde el TUI
**Origen:** Observación durante desarrollo  
**Contexto:** El modelo de Whisper está hardcodeado como `small` en `runner.run_transcribe()`. No hay forma de cambiarlo sin editar el código.  
**Mejora esperada:** Pregunta opcional en el TUI: `¿Qué modelo Whisper usar? (tiny/small/medium)` con `small` como default.

---

### B-010 — Inicialización del repo en GitHub
**Origen:** Decisión pendiente  
**Contexto:** El proyecto no tiene repositorio remoto. Sin repo, no hay historial compartido, CI/CD, ni posibilidad de colaborar.  
**Mejora esperada:** Crear repo en GitHub, configurar `.gitignore` correcto (`.env`, `output/`, `videos/`, `__pycache__`), y migrar este backlog a Issues.

---

*Última actualización: 2026-04-16 — agregado B-011*
