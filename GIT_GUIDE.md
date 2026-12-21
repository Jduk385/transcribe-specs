# Git Guide — Flujo profesional

## Configuración inicial (una sola vez)

```bash
git config --global user.name "Tu Nombre"
git config --global user.email "tu@email.com"
git config --global init.defaultBranch main
```

> **¿Por qué `--global`?** Aplica la configuración a todos tus repos en esta máquina. Sin `--global` solo aplica al repo actual. Tu nombre y email son tu firma en cada commit — si no están configurados, tus commits quedan anónimos.

> **¿Por qué `init.defaultBranch main`?** Git históricamente usaba `master` como nombre por defecto. La industria migró a `main`. Esta config evita el warning cada vez que hacés `git init`.

Verificá que quedó bien:

```bash
git config --global --list
```

---

## Crear un repo desde cero

```bash
git init
```

> **¿Por qué `git init`?** Crea la carpeta oculta `.git/` en la raíz del proyecto. Ahí vive todo: el historial, las ramas, la config local. Sin esa carpeta no hay repositorio.

```bash
git branch -m master main
```

> **¿Por qué `-m`?** Es la flag de "move/rename". Renombrá la rama actual sin perder nada.

Creá el `.gitignore` ANTES del primer commit. Una vez que un archivo entra al historial, sacarlo es un dolor.

```bash
git add .
git commit -m "feat: initial project setup"
```

```bash
git remote add origin git@github.com:usuario/repo.git
```

> **¿Por qué `origin`?** Es el nombre convencional para el remoto principal. Podrías llamarlo de otra forma, pero todo el mundo usa `origin` — no rompas esa convención sin razón.

> **¿Por qué SSH en vez de HTTPS?** Con SSH no te pide usuario y contraseña en cada push. Con HTTPS necesitás un Personal Access Token. SSH es más cómodo y seguro a largo plazo.

```bash
git push -u origin main
```

> **¿Por qué `-u`?** La flag `-u` (upstream) le dice a Git que de ahora en más, cuando hagas `git push` o `git pull` sin argumentos, use `origin main` por defecto. Solo se hace UNA vez, en el primer push. Después alcanza con `git push`.

---

## Flujo diario — Feature Branch Workflow

> `main` = código que funciona, siempre. Nunca se toca directamente.

### 1. Actualizate antes de arrancar

```bash
git checkout main
git pull
```

> **¿Por qué `git pull` antes?** Siempre arrancás desde el estado más reciente de `main`. Si alguien (o vos desde otra máquina) hizo cambios, los traés antes de crear tu rama. Evita conflictos innecesarios.

### 2. Creá una rama para el cambio

```bash
git checkout -b feat/nombre-del-cambio
```

> **¿Por qué `-b`?** Sin `-b`, `git checkout` solo cambia de rama. Con `-b` la crea Y te mueve a ella en un solo paso. Es equivalente a:
> ```bash
> git branch feat/nombre-del-cambio   # crear
> git checkout feat/nombre-del-cambio # moverse
> ```
> Con `-b` hacés ambas cosas de una.

> **¿Por qué trabajar en una rama separada?** Porque `main` tiene que estar siempre funcional. Tu rama es tu espacio de trabajo — podés romper cosas, experimentar, hacer commits intermedios. Nadie se ve afectado hasta que vos decidas mergear.

### 3. Trabajá y commitea en tu rama

```bash
git status
```

> **¿Por qué siempre `git status` primero?** Para saber exactamente en qué estado está tu working tree antes de tocar nada. Archivos en rojo = sin trackear o modificados. Archivos en verde = en staging, listos para commitear.

```bash
git diff
```

> **¿Por qué `git diff`?** Te muestra línea por línea qué cambió pero todavía no está en staging. Es tu revisión antes de agregar. Un profesional NUNCA agrega a ciegas.

```bash
git add <archivos>
```

> **¿Por qué no `git add .` siempre?** Porque `git add .` agrega TODO lo que cambió, incluyendo archivos que no querés commitear todavía. Ser explícito te da control. Dicho esto, si revisaste con `git status` y todo está bien, `git add .` es perfectamente válido.

```bash
git commit -m "feat: descripción"
```

> **¿Por qué mensajes descriptivos?** El historial de commits es la documentación del proyecto. En 6 meses vas a querer entender por qué se hizo un cambio sin tener que leer todo el código. "fix stuff" no ayuda a nadie.

### 4. Subí tu rama a GitHub

```bash
git push -u origin feat/nombre-del-cambio
```

> **¿Por qué subir la rama?** Dos razones: backup (si se rompe tu máquina, no perdés nada) y visibilidad (si trabajás en equipo, otros pueden ver tu progreso o ayudarte).

### 5. Integrá a main cuando esté listo

```bash
git checkout main
git merge feat/nombre-del-cambio
git push
```

> **¿Por qué `git checkout main` antes del merge?** Porque el merge trae los cambios de la otra rama HACIA la rama en la que estás parado. Tenés que estar en `main` para mergear hacia `main`.

O mejor: abrí un **Pull Request** en GitHub para tener registro y posibilidad de review.

### 6. Limpiá la rama mergeada

```bash
git branch -d feat/nombre-del-cambio          # local
git push origin --delete feat/nombre-del-cambio  # remoto
```

> **¿Por qué `-d` y no `-D`?** La flag `-d` (minúscula) es segura — solo borra la rama si ya fue mergeada. `-D` (mayúscula) la borra sin importar nada. Usá siempre `-d` para evitar borrar trabajo sin mergear por accidente.

> **¿Por qué limpiar las ramas?** Las ramas viejas son ruido. Con el tiempo acumulás decenas de ramas que ya no sirven y es difícil encontrar las activas. Una vez mergeada, la rama no tiene razón de existir.

---

## Convención de nombres de ramas

```
feat/cli-tui
fix/lazy-import-test
chore/update-dependencies
docs/readme-setup
refactor/specgen-loader
```

> Mismo prefijo que Conventional Commits. Cuando ves la rama ya sabés qué tipo de cambio es. Consistencia total.

---

## Conventional Commits

Formato:
```
<tipo>: <descripción en presente, minúscula, sin punto final>
```

| Tipo | Cuándo usarlo |
|------|--------------|
| `feat` | nueva funcionalidad |
| `fix` | corrección de bug |
| `chore` | config, dependencias, tareas de mantenimiento |
| `docs` | solo documentación |
| `refactor` | refactoring sin cambio de comportamiento |
| `test` | solo tests |
| `ci` | cambios en pipelines de CI/CD |

Ejemplos:
```bash
git commit -m "feat: add interactive TUI menu with questionary"
git commit -m "fix: lazy import not verified at call time"
git commit -m "chore: update dependencies in requirements.txt"
git commit -m "docs: add setup instructions to README"
```

> **¿Por qué este estándar?** Porque el historial de commits se vuelve legible por humanos Y por herramientas. Hay tools que generan CHANGELOGs automáticamente leyendo los commits. Además, cuando alguien nuevo entra al proyecto, puede entender la evolución del código leyendo el log.

---

## Diagrama del flujo

```
main        ●────────────────────────────────●─── (siempre funcional)
                \                           /
feat/algo        ●──●──●──●──●──●──●──●──●
                  trabajás acá libremente
```

---

## Comandos útiles del día a día

```bash
# Estado del working tree — siempre el primero que corrés
git status

# Cambios no staged (lo que editaste pero no agregaste)
git diff

# Cambios staged (lo que ya está listo para commitear)
git diff --staged

# Historial resumido — una línea por commit
git log --oneline

# Historial con visualización de ramas
git log --oneline --graph --all

# Guardás cambios temporalmente sin commitear (útil si te piden cambiar de rama urgente)
git stash

# Recuperás lo guardado con stash
git stash pop

# Listado de ramas locales
git branch

# Locales + remotas
git branch -a
```

---

## Deshacer cosas (sin entrar en pánico)

```bash
# Sacar un archivo del staging (sin perder los cambios)
git restore --staged <archivo>
```
> Deshace el `git add`. El archivo vuelve a rojo pero los cambios siguen en tu disco.

```bash
# Descartar cambios en working directory
git restore <archivo>
```
> ⚠️ **Irreversible** — descarta los cambios no commiteados del archivo. Usalo con cuidado.

```bash
# Modificar el último commit (SOLO si todavía NO fue pusheado)
git commit --amend -m "mensaje corregido"
```
> Nunca uses `--amend` sobre un commit que ya subiste a GitHub. Reescribís el historial y rompés el repo para todos.

```bash
# Ver a qué commit apunta HEAD
git log -1
```
> `HEAD` es siempre el commit en el que estás parado. Este comando te muestra cuál es.

---

## Reglas de oro

1. **Nunca pusheés directo a `main`** — siempre rama + merge/PR.
2. **Nunca hagas `git add .` a ciegas** — siempre revisá con `git status` y `git diff` primero.
3. **Un commit = una intención** — no mezcles features con fixes en el mismo commit.
4. **Los mensajes de commit son para humanos** — alguien tiene que entender qué hiciste sin leer el código.
5. **Nunca subas `.env`** — si ya lo subiste, cambiá las claves inmediatamente. Hay bots que las roban en segundos.
6. **`git push --force` es tu último recurso** — nunca en `main`, y solo cuando sabés exactamente qué estás haciendo y por qué.
