"""
test_cli_app.py
───────────────
Tests para src/cli/app.py.

Escenarios del spec:
  - main() lista proyectos de videos/ y presenta prompt de selección
  - main() sin proyectos imprime mensaje y retorna
  - paso Transcribir: selección de video, delega a runner.run_transcribe
  - paso Transcribir sin videos: imprime mensaje, no llama runner
  - paso Generar specs: selección de transcripción, delega a runner.run_specgen
  - paso Generar specs sin transcripciones: imprime mensaje, no llama runner
  - paso Publicar Jira: delega a runner.run_jira con el proyecto correcto
  - paso Publicar Jira sin specs: imprime mensaje, no llama runner
  - paso Publicar Jira muestra resumen con creados, actualizados y errores
  - paso Publicar Jira con errores muestra detalle del error por archivo
  - paso Pipeline completo: delega a runner.run_pipeline con el proyecto
  - menú de pasos presenta exactamente 5 opciones (4 acciones + Salir)
"""

from unittest.mock import patch, MagicMock

from src.cli.app import main


# ── Helpers ───────────────────────────────────────────────────────────────────

def _make_select_mock(*return_values):
    """Crea un mock de questionary.select().ask() que retorna los valores dados."""
    select_mock = MagicMock()
    ask_mock = MagicMock()
    ask_mock.side_effect = list(return_values)
    select_mock.return_value = MagicMock(ask=ask_mock)
    return select_mock, ask_mock


# ── 4.1: main() lista proyectos ───────────────────────────────────────────────

def test_main_lists_projects_from_videos_dir():
    """main() usa os.listdir('videos/') para obtener proyectos disponibles.

    Dado videos/ con 2 subcarpetas, el prompt de selección es presentado
    al usuario con esos nombres.
    """
    select_mock, ask_mock = _make_select_mock("alpha", "Salir")

    with patch("os.listdir", return_value=["alpha", "beta"]), \
         patch("os.path.isdir", return_value=True), \
         patch("questionary.select", select_mock) as mock_select:
        main()

    # questionary.select debe haber sido llamado con los proyectos como choices
    first_call_kwargs = mock_select.call_args_list[0]
    choices = first_call_kwargs[1].get("choices") or first_call_kwargs[0][1]
    assert "alpha" in choices
    assert "beta" in choices


# ── 4.2: main() sin proyectos ─────────────────────────────────────────────────

def test_main_no_projects_prints_message_and_returns(capsys):
    """main() con videos/ vacío imprime mensaje y retorna sin llamar questionary de pasos."""
    select_mock = MagicMock()

    with patch("os.listdir", return_value=[]), \
         patch("os.path.isdir", return_value=True), \
         patch("questionary.select", select_mock):
        main()

    captured = capsys.readouterr()
    assert "No hay proyectos disponibles en videos/" in captured.out
    # El select de pasos NO debe haberse llamado
    select_mock.assert_not_called()


# ── 4.3: paso Transcribir ─────────────────────────────────────────────────────

def test_main_transcribe_step_calls_runner_run_transcribe():
    """Paso Transcribir llama runner.run_transcribe con el proyecto y video correctos."""
    # Sequence: proyecto → paso → video → Salir (para salir del loop)
    select_mock, ask_mock = _make_select_mock(
        "myproject",   # selección de proyecto
        "Transcribir",  # selección de paso
        "demo.mp4",    # selección de video
        "Salir",       # salir del menú de pasos
    )

    with patch("os.listdir", side_effect=[["myproject"], ["demo.mp4"]]), \
         patch("os.path.isdir", return_value=True), \
         patch("questionary.select", select_mock), \
         patch("src.cli.app.runner.run_transcribe") as mock_rt:
        main()

    mock_rt.assert_called_once_with("myproject", "videos/myproject/demo.mp4")


# ── 4.4: paso Transcribir sin videos ─────────────────────────────────────────

def test_main_transcribe_no_videos_prints_message(capsys):
    """Paso Transcribir con directorio vacío imprime mensaje y no llama runner."""
    select_mock, ask_mock = _make_select_mock(
        "myproject",    # selección de proyecto
        "Transcribir",  # selección de paso (retorna al menú)
        "Salir",        # salir del menú de pasos
    )

    with patch("os.listdir", side_effect=[["myproject"], []]), \
         patch("os.path.isdir", return_value=True), \
         patch("questionary.select", select_mock), \
         patch("src.cli.app.runner.run_transcribe") as mock_rt:
        main()

    captured = capsys.readouterr()
    assert "No hay videos en videos/myproject/" in captured.out
    mock_rt.assert_not_called()


# ── 4.5: paso Generar specs ───────────────────────────────────────────────────

def test_main_specgen_step_calls_runner_run_specgen():
    """Paso Generar specs llama runner.run_specgen con proyecto y json_path correctos."""
    select_mock, ask_mock = _make_select_mock(
        "myproject",               # selección de proyecto
        "Generar specs",           # selección de paso
        "demo_transcription.json",  # selección de transcripción
        "Salir",                   # salir del menú de pasos
    )

    with patch("os.listdir", side_effect=[["myproject"], ["demo_transcription.json"]]), \
         patch("os.path.isdir", return_value=True), \
         patch("os.path.exists", return_value=True), \
         patch("questionary.select", select_mock), \
         patch("src.cli.app.runner.run_specgen") as mock_rsg:
        main()

    mock_rsg.assert_called_once_with(
        "myproject",
        "output/myproject/transcriptions/demo_transcription.json",
    )


# ── 4.6: paso Generar specs sin transcripciones ───────────────────────────────

def test_main_specgen_no_transcriptions_prints_message(capsys):
    """Paso Generar specs sin transcripciones imprime mensaje y no llama runner."""
    select_mock, ask_mock = _make_select_mock(
        "myproject",     # selección de proyecto
        "Generar specs",  # selección de paso (retorna al menú)
        "Salir",         # salir del menú de pasos
    )

    with patch("os.listdir", side_effect=[["myproject"], []]), \
         patch("os.path.isdir", return_value=True), \
         patch("os.path.exists", return_value=True), \
         patch("questionary.select", select_mock), \
         patch("src.cli.app.runner.run_specgen") as mock_rsg:
        main()

    captured = capsys.readouterr()
    assert "No hay transcripciones en output/myproject/transcriptions/" in captured.out
    mock_rsg.assert_not_called()


# ── 4.7: paso Publicar Jira ───────────────────────────────────────────────────

def test_main_jira_step_calls_runner_run_jira_with_selected_files():
    """Paso Publicar Jira muestra checkbox y llama runner.run_jira con files seleccionados.

    SC-01: Selección parcial — el usuario selecciona 1 de los specs disponibles.
    """
    select_mock, ask_mock = _make_select_mock(
        "myproject",      # selección de proyecto
        "Publicar Jira",  # selección de paso
        "Salir",          # salir del menú de pasos
    )

    checkbox_mock = MagicMock()
    checkbox_mock.return_value = MagicMock(ask=MagicMock(return_value=["story1.md"]))

    with patch("os.listdir", side_effect=[["myproject"], ["story1.md"]]), \
         patch("os.path.isdir", return_value=True), \
         patch("questionary.select", select_mock), \
         patch("questionary.checkbox", checkbox_mock), \
         patch("src.cli.app.runner.run_jira") as mock_rj:
        main()

    mock_rj.assert_called_once_with(
        "myproject",
        files=["output/myproject/specs/story1.md"],
    )


def test_main_jira_no_selection_prints_message(capsys):
    """Paso Publicar Jira sin selección imprime mensaje y no llama runner.

    SC-02: el usuario no marca ninguno → "No se seleccionó ningún spec."
    """
    select_mock, ask_mock = _make_select_mock(
        "myproject",      # selección de proyecto
        "Publicar Jira",  # selección de paso
        "Salir",          # salir del menú de pasos
    )

    checkbox_mock = MagicMock()
    checkbox_mock.return_value = MagicMock(ask=MagicMock(return_value=[]))

    with patch("os.listdir", side_effect=[["myproject"], ["story1.md"]]), \
         patch("os.path.isdir", return_value=True), \
         patch("questionary.select", select_mock), \
         patch("questionary.checkbox", checkbox_mock), \
         patch("src.cli.app.runner.run_jira") as mock_rj:
        main()

    captured = capsys.readouterr()
    assert "No se seleccionó ningún spec." in captured.out
    mock_rj.assert_not_called()


# ── 4.8: paso Publicar Jira sin specs ────────────────────────────────────────

def test_main_jira_no_specs_prints_message(capsys):
    """Paso Publicar Jira sin specs imprime mensaje y no llama runner."""
    select_mock, ask_mock = _make_select_mock(
        "myproject",      # selección de proyecto
        "Publicar Jira",  # selección de paso (retorna al menú)
        "Salir",          # salir del menú de pasos
    )

    with patch("os.listdir", side_effect=[["myproject"], []]), \
         patch("os.path.isdir", return_value=True), \
         patch("os.path.exists", return_value=True), \
         patch("questionary.select", select_mock), \
         patch("src.cli.app.runner.run_jira") as mock_rj:
        main()

    captured = capsys.readouterr()
    assert "No hay specs en output/myproject/specs/" in captured.out
    mock_rj.assert_not_called()


# ── 4.9: paso Pipeline completo ──────────────────────────────────────────────

def test_main_pipeline_step_calls_runner_run_pipeline():
    """Paso Pipeline completo llama runner.run_pipeline con el proyecto correcto."""
    select_mock, ask_mock = _make_select_mock(
        "myproject",          # selección de proyecto
        "Pipeline completo",  # selección de paso
        "Salir",              # salir del menú de pasos
    )

    with patch("os.listdir", return_value=["myproject"]), \
         patch("os.path.isdir", return_value=True), \
         patch("questionary.select", select_mock), \
         patch("src.cli.app.runner.run_pipeline") as mock_rp:
        main()

    mock_rp.assert_called_once_with("myproject")


# ── 4.11: paso Publicar Jira muestra resumen post-publicación ─────────────────

def test_main_jira_shows_summary_after_publish(capsys):
    """Paso Publicar Jira muestra resumen con creados, actualizados y errores.

    SC: runner.run_jira retorna 1 creado + 1 actualizado + 1 error →
    la salida debe incluir conteos y keys de los issues publicados.
    """
    select_mock, ask_mock = _make_select_mock(
        "myproject",      # selección de proyecto
        "Publicar Jira",  # selección de paso
        "Salir",          # salir del menú de pasos
    )

    checkbox_mock = MagicMock()
    checkbox_mock.return_value = MagicMock(
        ask=MagicMock(return_value=["s1.md", "s2.md", "s3.md"])
    )

    jira_results = [
        {"file": "output/myproject/specs/s1.md", "key": "PROA-1", "url": "http://x/PROA-1",
         "status": "created", "error": None},
        {"file": "output/myproject/specs/s2.md", "key": "PROA-2", "url": "http://x/PROA-2",
         "status": "updated", "error": None},
        {"file": "output/myproject/specs/s3.md", "key": None, "url": None,
         "status": "error", "error": "400 Bad Request"},
    ]

    with patch("os.listdir", side_effect=[["myproject"], ["s1.md", "s2.md", "s3.md"]]), \
         patch("os.path.isdir", return_value=True), \
         patch("questionary.select", select_mock), \
         patch("questionary.checkbox", checkbox_mock), \
         patch("src.cli.app.runner.run_jira", return_value=jira_results):
        main()

    captured = capsys.readouterr()
    assert "PROA-1" in captured.out
    assert "PROA-2" in captured.out
    assert "1 creado" in captured.out
    assert "1 actualizado" in captured.out
    assert "1 error" in captured.out


def test_main_jira_shows_error_detail_in_summary(capsys):
    """Paso Publicar Jira muestra el detalle del error por archivo fallido.

    SC: cuando hay un error, se muestra el nombre del archivo y el mensaje.
    """
    select_mock, ask_mock = _make_select_mock(
        "myproject",
        "Publicar Jira",
        "Salir",
    )

    checkbox_mock = MagicMock()
    checkbox_mock.return_value = MagicMock(
        ask=MagicMock(return_value=["bad.md"])
    )

    jira_results = [
        {"file": "output/myproject/specs/bad.md", "key": None, "url": None,
         "status": "error", "error": "401 Unauthorized"},
    ]

    with patch("os.listdir", side_effect=[["myproject"], ["bad.md"]]), \
         patch("os.path.isdir", return_value=True), \
         patch("questionary.select", select_mock), \
         patch("questionary.checkbox", checkbox_mock), \
         patch("src.cli.app.runner.run_jira", return_value=jira_results):
        main()

    captured = capsys.readouterr()
    assert "bad.md" in captured.out
    assert "401 Unauthorized" in captured.out


# ── 4.10: menú presenta exactamente 5 opciones ───────────────────────────────

def test_main_menu_presents_five_options():
    """El menú de pasos presenta exactamente 5 opciones al usuario:
    Transcribir, Generar specs, Publicar Jira, Pipeline completo y Salir.
    """
    captured_choices = []

    def fake_select(message, choices, **kwargs):
        captured_choices.append(choices)
        ask_mock = MagicMock()
        # Primera llamada (proyectos) → retorna "myproject"
        # Segunda llamada (pasos) → retorna "Pipeline completo" (para capturar choices)
        # Tercera llamada (loop vuelve al menú) → retorna "Salir"
        if len(captured_choices) == 1:
            ask_mock.return_value = "myproject"
        elif len(captured_choices) == 2:
            ask_mock.return_value = "Pipeline completo"
        else:
            ask_mock.return_value = "Salir"
        return MagicMock(ask=lambda: ask_mock.return_value)

    with patch("os.listdir", return_value=["myproject"]), \
         patch("os.path.isdir", return_value=True), \
         patch("questionary.select", side_effect=fake_select), \
         patch("src.cli.app.runner.run_pipeline"):
        main()

    # La segunda llamada a select es el menú de pasos (5 opciones: 4 acciones + Salir)
    assert len(captured_choices) >= 2, "El menú de pasos no fue presentado"
    step_choices = captured_choices[1]
    assert len(step_choices) == 5
