# transcribe-specs — Documento Técnico MVP

## Problema

Las reuniones de equipo generan decisiones y requerimientos que quedan dispersos en grabaciones de video o audio. Trasladar esa información a tickets de Jira es un proceso manual, repetitivo y propenso a pérdida de contexto.

---

## Solución

**transcribe-specs** es un pipeline que automatiza ese proceso de extremo a extremo:

```
Video / Audio
     │
     ▼
Whisper (transcripción local con GPU)
     │
     ▼
LLM — GitHub Models (genera Historias de Usuario en Markdown)
     │
     ▼
Jira Cloud API v3 (publica los tickets con descripción ADF)
```

El usuario interactúa con un **TUI interactivo** (terminal) que guía cada paso de forma simple, sin necesidad de conocer los detalles técnicos internos.

---

## Flujo de uso

```
1. Colocar el video/audio en   videos/{proyecto}/
2. Ejecutar el TUI             python -m src.cli
3. Seleccionar el paso:
      1. Transcribir video
      2. Generar specs (.md)
      3. Publicar en Jira       ← permite seleccionar individualmente qué tickets crear
      4. Pipeline completo (1 → 2 → 3)
```

### Ejemplo — selección de specs a publicar

```
? Seleccioná los specs a publicar en Jira:
  ❯ ◉ us-001-integracion-con-la-api-de-pagos.md
    ◯ us-002-implementar-flujo-de-checkout.md
    ◉ us-003-manejo-de-errores.md
```

Una vez publicado, el TUI muestra un resumen con los tickets creados o actualizados en Jira.

---

## Stack tecnológico

| Componente | Tecnología | Rol |
|---|---|---|
| Transcripción | `faster-whisper` + CUDA | Convierte audio/video a texto localmente con GPU |
| Generación de specs | GitHub Models (OpenAI SDK) | LLM que genera Historias de Usuario estructuradas |
| Publicación | Jira Cloud API v3 | Crea/actualiza issues con descripción en formato ADF |
| TUI | `questionary` | Interfaz de terminal interactiva |
| Entorno | Conda / Docker | Reproducibilidad del ambiente |
| Tests | `pytest` + Strict TDD | Cobertura completa de los módulos críticos |
| Tipado estático | `mypy` | Seguridad de tipos en todo el codebase |

---

## Estructura del proyecto

```
transcribe-specs/
├── src/
│   ├── transcribe.py              ← Transcripción con Whisper
│   ├── cli/                       ← TUI interactivo (entry point)
│   ├── specgen/                   ← Generación de HUs con LLM
│   └── jira_publisher/            ← Publicación en Jira (upsert)
├── videos/{proyecto}/             ← Input: videos de reuniones
├── output/{proyecto}/
│   ├── transcriptions/            ← Transcripciones generadas (.txt / .json)
│   └── specs/                     ← Historias de Usuario en Markdown (.md)
├── tests/                         ← Suite de tests
├── docker/                        ← Dockerfile + docker-compose con GPU
└── environment.yml                ← Ambiente Conda reproducible
```

---

## Configuración requerida

Archivo `.env` en la raíz del proyecto:

```env
JIRA_URL=https://tu-org.atlassian.net
JIRA_EMAIL=tu@email.com
JIRA_API_TOKEN=tu_api_token
JIRA_PROJECT_KEY=PROA
JIRA_CLASIFICACION_ID=10851
JIRA_EPIC_KEY=PROA-XXXXX        # Épica a la que se asocian las HUs

GITHUB_TOKEN=tu_github_token    # Para acceso a GitHub Models (LLM)
```

---

## Cómo ejecutar

### Requisitos
- GPU NVIDIA con CUDA (recomendado para Whisper)
- Conda o Docker

### Opción A — Conda

```bash
conda env create -f environment.yml
conda activate transcribe-specs
python -m src.cli
```

### Opción B — Docker

```bash
cd docker
docker compose up --build
```

---

## Estado actual del MVP

| Funcionalidad | Estado |
|---|---|
| Transcripción de video/audio con GPU | ✅ Implementado |
| Generación de Historias de Usuario con LLM | ✅ Implementado |
| Publicación en Jira (upsert: crea o actualiza) | ✅ Implementado |
| TUI interactivo con selección de specs | ✅ Implementado |
| Feedback post-publicación en terminal | ✅ Implementado |
| Soporte Docker con GPU | ✅ Implementado |
| Suite de tests (Strict TDD) | ✅ 126 tests — 0 fallos |

---

## Consideraciones técnicas destacadas

- **Upsert en Jira**: antes de crear un ticket, el sistema busca por título exacto. Si ya existe, lo actualiza en lugar de duplicarlo.
- **Transcripción local**: Whisper corre en la máquina con GPU — no se envía audio a ningún servicio externo.
- **LLM vía GitHub Models**: no requiere cuenta de OpenAI; se autentica con un GitHub Token estándar.
- **Separación de responsabilidades**: cada etapa del pipeline (transcribir, generar, publicar) es independiente y puede ejecutarse por separado.
