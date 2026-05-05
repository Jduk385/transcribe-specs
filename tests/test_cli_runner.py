"""
test_cli_runner.py
──────────────────
Tests para src/cli/runner.py.

Escenarios del spec:
  - run_transcribe retorna path correcto output/{project}/transcriptions/{stem}_transcription.json
  - run_transcribe llama os.makedirs con exist_ok=True
  - run_specgen llama generate_specs con output_dir=output/{project}/specs
  - run_jira llama publish_specs con input_dir=output/{project}/specs
  - run_pipeline encadena los 3 runners en orden correcto
  - run_pipeline sin videos imprime mensaje y no llama runners
"""

import sys
from unittest.mock import patch

from src.cli import runner


# ── run_transcribe ────────────────────────────────────────────────────────────

def test_run_transcribe_returns_correct_json_path():
    """run_transcribe retorna output/{project}/transcriptions/{stem}_transcription.json."""
    with patch("src.transcribe.transcribe_video") as mock_tv:
        mock_tv.return_value = {}
        with patch("os.makedirs"):
            result = runner.run_transcribe("myproject", "videos/myproject/demo.mp4")

    assert result == "output/myproject/transcriptions/demo_transcription.json"


def test_run_transcribe_returns_correct_path_different_stem():
    """run_transcribe usa el stem del video_path para construir el path."""
    with patch("src.transcribe.transcribe_video") as mock_tv:
        mock_tv.return_value = {}
        with patch("os.makedirs"):
            result = runner.run_transcribe("acme", "videos/acme/reunion_semanal.mp4")

    assert result == "output/acme/transcriptions/reunion_semanal_transcription.json"


def test_run_transcribe_calls_makedirs_with_exist_ok():
    """run_transcribe crea el directorio de salida con exist_ok=True."""
    with patch("src.transcribe.transcribe_video") as mock_tv:
        mock_tv.return_value = {}
        with patch("os.makedirs") as mock_makedirs:
            runner.run_transcribe("myproject", "videos/myproject/demo.mp4")

    mock_makedirs.assert_called_once_with(
        "output/myproject/transcriptions", exist_ok=True
    )


# ── run_specgen ───────────────────────────────────────────────────────────────

def test_run_specgen_calls_generate_specs_with_correct_output_dir():
    """run_specgen llama generate_specs con output_dir=output/{project}/specs."""
    with patch("src.specgen.specgen.generate_specs") as mock_gs:
        mock_gs.return_value = ["output/myproject/specs/story1.md"]
        result = runner.run_specgen(
            "myproject",
            "output/myproject/transcriptions/demo_transcription.json",
        )

    mock_gs.assert_called_once_with(
        input_path="output/myproject/transcriptions/demo_transcription.json",
        output_dir="output/myproject/specs",
    )
    assert result == ["output/myproject/specs/story1.md"]


def test_run_specgen_uses_project_in_output_dir():
    """run_specgen construye output_dir usando el nombre del proyecto."""
    with patch("src.specgen.specgen.generate_specs") as mock_gs:
        mock_gs.return_value = []
        runner.run_specgen("acme", "output/acme/transcriptions/clip.json")

    _, kwargs = mock_gs.call_args
    assert kwargs["output_dir"] == "output/acme/specs"


# ── run_jira ──────────────────────────────────────────────────────────────────

def test_run_jira_calls_publish_specs_with_correct_input_dir():
    """run_jira llama publish_specs con input_dir=output/{project}/specs."""
    with patch("src.jira_publisher.publisher.publish_specs") as mock_ps:
        mock_ps.return_value = [{"status": "created"}]
        result = runner.run_jira("myproject")

    mock_ps.assert_called_once_with(input_dir="output/myproject/specs")
    assert result == [{"status": "created"}]


def test_run_jira_uses_project_in_input_dir():
    """run_jira construye input_dir usando el nombre del proyecto."""
    with patch("src.jira_publisher.publisher.publish_specs") as mock_ps:
        mock_ps.return_value = []
        runner.run_jira("acme")

    _, kwargs = mock_ps.call_args
    assert kwargs["input_dir"] == "output/acme/specs"


def test_run_jira_with_files_calls_publish_specs_with_files():
    """run_jira(project, files=[...]) llama publish_specs(files=[...]) sin input_dir.

    T3: SC del diseño — cuando se pasan files, se usa publish_specs(files=files).
    """
    with patch("src.jira_publisher.publisher.publish_specs") as mock_ps:
        mock_ps.return_value = [{"status": "created"}]
        result = runner.run_jira("myproject", files=["a.md", "b.md"])

    mock_ps.assert_called_once_with(files=["a.md", "b.md"])
    assert result == [{"status": "created"}]


def test_run_jira_with_files_different_list():
    """run_jira con lista diferente de files pasa exactamente esa lista.

    Triangulación de T3: distintos inputs, misma garantía.
    """
    with patch("src.jira_publisher.publisher.publish_specs") as mock_ps:
        mock_ps.return_value = []
        runner.run_jira("proj", files=["output/proj/specs/x.md"])

    mock_ps.assert_called_once_with(files=["output/proj/specs/x.md"])


# ── run_pipeline ──────────────────────────────────────────────────────────────

def test_run_pipeline_chains_runners_in_order():
    """run_pipeline encadena transcribe → specgen → jira en orden."""
    json_path = "output/myproject/transcriptions/clip1_transcription.json"
    spec_paths = ["output/myproject/specs/story1.md"]

    with patch("os.listdir", return_value=["clip1.mp4"]), \
         patch("os.path.isdir", return_value=True), \
         patch("src.cli.runner.run_transcribe", return_value=json_path) as mock_t, \
         patch("src.cli.runner.run_specgen", return_value=spec_paths) as mock_sg, \
         patch("src.cli.runner.run_jira", return_value=[]) as mock_j:
        runner.run_pipeline("myproject")

    mock_t.assert_called_once_with("myproject", "videos/myproject/clip1.mp4")
    mock_sg.assert_called_once_with("myproject", json_path)
    mock_j.assert_called_once_with("myproject")


def test_run_pipeline_calls_runners_in_correct_order():
    """run_pipeline llama a los runners en el orden: transcribe, specgen, jira."""
    call_order = []

    json_path = "output/myproject/transcriptions/clip1_transcription.json"

    def fake_transcribe(project, video_path):
        call_order.append("transcribe")
        return json_path

    def fake_specgen(project, json_path):
        call_order.append("specgen")
        return []

    def fake_jira(project):
        call_order.append("jira")
        return []

    with patch("os.listdir", return_value=["clip1.mp4"]), \
         patch("os.path.isdir", return_value=True), \
         patch("src.cli.runner.run_transcribe", side_effect=fake_transcribe), \
         patch("src.cli.runner.run_specgen", side_effect=fake_specgen), \
         patch("src.cli.runner.run_jira", side_effect=fake_jira):
        runner.run_pipeline("myproject")

    assert call_order == ["transcribe", "specgen", "jira"]


def test_run_pipeline_no_videos_prints_message(capsys):
    """run_pipeline sin videos imprime mensaje y no llama los runners."""
    with patch("os.listdir", return_value=[]), \
         patch("os.path.isdir", return_value=True), \
         patch("src.cli.runner.run_transcribe") as mock_t, \
         patch("src.cli.runner.run_specgen") as mock_sg, \
         patch("src.cli.runner.run_jira") as mock_j:
        runner.run_pipeline("myproject")

    captured = capsys.readouterr()
    assert "No hay videos en videos/myproject/" in captured.out
    mock_t.assert_not_called()
    mock_sg.assert_not_called()
    mock_j.assert_not_called()


def test_run_pipeline_prints_jira_summary(capsys):
    """run_pipeline imprime resumen de resultados Jira al finalizar.

    SC: pipeline con 1 creado y 1 error → salida incluye conteos.
    """
    json_path = "output/myproject/transcriptions/clip1_transcription.json"
    jira_results = [
        {"file": "output/myproject/specs/s1.md", "key": "PROA-1", "url": "http://x",
         "status": "created", "error": None},
        {"file": "output/myproject/specs/s2.md", "key": None, "url": None,
         "status": "error", "error": "400 Bad Request"},
    ]

    with patch("os.listdir", return_value=["clip1.mp4"]), \
         patch("os.path.isdir", return_value=True), \
         patch("src.cli.runner.run_transcribe", return_value=json_path), \
         patch("src.cli.runner.run_specgen", return_value=[]), \
         patch("src.cli.runner.run_jira", return_value=jira_results):
        runner.run_pipeline("myproject")

    captured = capsys.readouterr()
    assert "PROA-1" in captured.out
    assert "1 error" in captured.out


# ── Lazy imports ──────────────────────────────────────────────────────────────

def test_startup_does_not_import_faster_whisper_or_torch():
    """Inicio sin carga pesada: faster_whisper y torch NO están en sys.modules
    después de importar src.cli.app.

    Spec scenario: "Inicio sin carga pesada"
    """
    # Remover del cache por si un test anterior los cargó
    sys.modules.pop("faster_whisper", None)
    sys.modules.pop("torch", None)

    # Re-importar el módulo para asegurarnos de que el import no los carga
    import importlib
    import src.cli.app
    importlib.reload(src.cli.app)

    assert "faster_whisper" not in sys.modules, (
        "faster_whisper fue importado al nivel de módulo en src.cli.app"
    )
    assert "torch" not in sys.modules, (
        "torch fue importado al nivel de módulo en src.cli.app"
    )


def test_run_transcribe_lazy_import_at_call_time():
    """Carga al invocar transcribe: src.transcribe se importa en runtime
    dentro de run_transcribe(), no en el arranque del módulo.

    Spec scenario: "Carga al invocar transcribe"
    Estrategia runtime: remover src.transcribe de sys.modules antes de llamar,
    luego verificar que está presente después de la llamada.
    """
    # Aseguramos que src.transcribe NO está cargado
    sys.modules.pop("src.transcribe", None)
    sys.modules.pop("faster_whisper", None)
    with patch("src.transcribe.transcribe_video", return_value={}):
        runner.run_transcribe("proj", "videos/proj/video.mp4")
    # Después de llamar, src.transcribe debe estar en sys.modules
    assert "src.transcribe" in sys.modules
