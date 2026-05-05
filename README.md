# transcribe-specs

Pipeline completo que automatiza la creación de tickets en Jira a partir de videos de reuniones.

```
Video/Audio → Whisper (transcripción) → LLM (genera specs) → Jira (publica tickets)
```

## Tecnologías

- **faster-whisper** — transcripción local con soporte GPU
- **GitHub Models (OpenAI SDK)** — generación de Historias de Usuario con LLM
- **Jira Cloud API v3** — publicación de issues con descripción ADF
- **questionary** — TUI interactivo para orquestar el pipeline
- **CUDA / NVIDIA GPU** — soporte nativo para transcripción acelerada

---

## Instalación

### Opción A — Conda (recomendado)

```bash
# Crear ambiente
conda env create -f environment.yml

# Activar
conda activate transcribe-specs
```

### Opción B — Docker con GPU

```bash
cd docker
docker compose up --build
```

---

## Uso — TUI interactivo

La forma principal de usar el proyecto es a través del TUI:

```bash
conda activate transcribe-specs
python -m src.cli
```

El menú guía al usuario paso a paso:

```
? ¿Qué proyecto querés procesar?
  ❯ pruebas

? ¿Qué paso querés ejecutar?
  ❯ 1. Transcribir video
    2. Generar specs (.md)
    3. Publicar en Jira
    4. Pipeline completo (1 → 2 → 3)
    Salir
```

**Paso 3 — Publicar en Jira** permite seleccionar individualmente qué specs publicar:

```
? Seleccioná los specs a publicar en Jira:
  ❯ ◉ us-001-integracion-con-la-api-de-pagos.md
    ◯ us-002-implementar-flujo-de-checkout.md
    ◉ us-003-manejo-de-errores.md
```

---

## Uso — Línea de comandos

Cada módulo también puede usarse de forma independiente:

```bash
# Transcribir un video
python src/transcribe.py --input videos/pruebas/reunion.mp3

# Generar specs desde una transcripción
python -m src.specgen.specgen --input output/pruebas/transcriptions/reunion_transcription.json

# Publicar specs en Jira
python -m src.jira_publisher.publisher --input output/pruebas/specs/
```

---

## Estructura del proyecto

```
transcribe-specs/
├── src/
│   ├── transcribe.py              ← Transcripción con Whisper
│   ├── cli/
│   │   ├── __init__.py
│   │   ├── __main__.py            ← Entry point: python -m src.cli
│   │   ├── app.py                 ← TUI con questionary
│   │   └── runner.py              ← Orquestación con lazy imports
│   ├── specgen/
│   │   ├── specgen.py             ← Generación de specs con LLM
│   │   ├── loader.py              ← Carga .txt / .json
│   │   ├── formatter.py           ← Formato Markdown de las HUs
│   │   └── writer.py              ← Escritura de archivos .md
│   └── jira_publisher/
│       ├── publisher.py           ← Orquestación del pipeline Jira
│       ├── client.py              ← HTTP client con reintentos (429)
│       ├── mapper.py              ← Convierte spec dict → payload ADF
│       └── reader.py              ← Parsea archivos .md
│
├── videos/
│   └── {proyecto}/                ← Videos de entrada por proyecto
│
├── output/
│   └── {proyecto}/
│       ├── transcriptions/        ← .txt y .json generados por Whisper
│       └── specs/                 ← .md generados por el LLM
│
├── tests/                         ← Suite completa (pytest, Strict TDD)
├── docker/
│   ├── Dockerfile
│   └── docker-compose.yml
├── environment.yml
└── requirements.txt
```

---

## Variables de entorno

Creá un archivo `.env` en la raíz del proyecto:

```env
# Jira
JIRA_URL=https://tu-org.atlassian.net
JIRA_EMAIL=tu@email.com
JIRA_API_TOKEN=tu_api_token
JIRA_PROJECT_KEY=PROA
JIRA_CLASIFICACION_ID=10851          # ID del valor "Evolutiva" en Clasificación Historia

# Opcional — épica a la que se asocian las HUs
JIRA_EPIC_KEY=PROA-260550

# GitHub Models (para generación de specs)
GITHUB_TOKEN=tu_github_token
```

> El API token de Jira se genera en: https://id.atlassian.com/manage-profile/security/api-tokens

### GITHUB_TOKEN — GitHub Models

El token se usa para autenticarse contra la API de GitHub Models (`https://models.inference.ai.azure.com`), que es compatible con el SDK de OpenAI.

**Pasos para generarlo:**

1. Ir a [github.com/settings/tokens](https://github.com/settings/tokens)
2. Crear un **Personal Access Token (classic)**
3. No requiere ningún scope adicional — los permisos de GitHub Models están habilitados por defecto en cualquier token válido
4. Copiarlo y pegarlo como `GITHUB_TOKEN` en el `.env`

> GitHub Models está disponible para cuentas con acceso habilitado. Si recibís un error 401/403, verificá que tu cuenta tenga acceso en [github.com/marketplace/models](https://github.com/marketplace/models).

### Modelo por defecto y cómo cambiarlo

El modelo por defecto es **`gpt-5`**. Podés cambiarlo de dos formas:

**Opción A — Argumento en la línea de comandos:**

```bash
python -m src.specgen.specgen --input output/pruebas/transcriptions/reunion.json --model gpt-4o
```

**Opción B — Variable de entorno en `.env`:**

```env
GITHUB_MODEL=gpt-4o
```

> Los modelos disponibles en GitHub Models los encontrás en [github.com/marketplace/models](https://github.com/marketplace/models). Algunos modelos populares: `gpt-4o`, `gpt-4o-mini`, `Meta-Llama-3.1-70B-Instruct`, `Mistral-large-2407`.

---

## GPU recomendada para Whisper

| Modelo | VRAM mínima | Compute type |
|--------|-------------|--------------|
| `tiny` / `base` | 1 GB | `int8` |
| `small` | 2 GB | `float16` |
| `medium` | 4 GB | `int8_float16` |
| `large-v3` | 8-10 GB | `float16` |

> Para GTX 1050 (3 GB) → usá **`small`** con `float16` ✅

---

## Tests

```bash
conda activate transcribe-specs
pytest
```

---

## Roadmap

- [x] Parte 1 — Transcripción con Whisper (GPU local / Docker)
- [x] Parte 2 — Generación de Historias de Usuario con LLM (GitHub Models)
- [x] Parte 3 — Publicación en Jira Cloud API v3 (con ADF, épica y clasificación)
- [x] Parte 4 — TUI interactivo por proyecto con selección de specs a publicar
