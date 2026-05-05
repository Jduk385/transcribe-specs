"""
transcribe.py
─────────────
Transcribe un video/audio usando faster-whisper con soporte GPU.

Modelos disponibles:
  tiny, base, small, medium, large-v2, large-v3, turbo

Para GTX 1050 (3 GB VRAM) se recomienda:
  - "small"  → ~2 GB, buena precisión, rápido
  - "medium" con compute_type="int8" → balance precisión/memoria

Uso:
    python src/transcribe.py --input videos/mi_video.mp4
    python src/transcribe.py --input videos/mi_video.mp4 --model medium --language es
"""

import argparse
import json
import os
import time
from pathlib import Path

from faster_whisper import WhisperModel


def transcribe_video(
    input_path: str,
    model_size: str = "small",
    language: str | None = None,
    device: str = "auto",
    compute_type: str = "auto",
    output_dir: str = "output",
) -> dict:
    """
    Transcribe un archivo de video o audio.

    Args:
        input_path:   Ruta al video/audio.
        model_size:   Tamaño del modelo Whisper.
        language:     Código de idioma (ej. "es", "en"). None = detección automática.
        device:       "cuda", "cpu" o "auto".
        compute_type: "float16", "int8", "int8_float16" o "auto".
        output_dir:   Directorio donde se guardarán los resultados.

    Returns:
        dict con 'text', 'segments', 'language', 'duration'.
    """
    # ── Resolución de dispositivo ──────────────────────────────────────────────
    if device == "auto":
        try:
            import torch
            device = "cuda" if torch.cuda.is_available() else "cpu"
        except ImportError:
            device = "cpu"

    if compute_type == "auto":
        if device == "cuda":
            try:
                import ctranslate2
                supported = ctranslate2.get_supported_compute_types("cuda")
                compute_type = "float16" if "float16" in supported else "int8"
            except Exception:
                compute_type = "int8"
        else:
            compute_type = "int8"

    print(f"[INFO] Dispositivo  : {device.upper()}")
    print(f"[INFO] Compute type : {compute_type}")
    print(f"[INFO] Modelo       : {model_size}")

    # ── Cargar modelo ─────────────────────────────────────────────────────────
    print("[INFO] Cargando modelo (puede tardar la primera vez)...")
    model = WhisperModel(model_size, device=device, compute_type=compute_type)

    # ── Transcribir ───────────────────────────────────────────────────────────
    print(f"[INFO] Transcribiendo: {input_path}")
    t0 = time.time()

    segments_gen, info = model.transcribe(
        input_path,
        language=language,
        beam_size=5,
        vad_filter=True,
        vad_parameters={"min_silence_duration_ms": 500},
    )

    print(
        f"[INFO] Idioma detectado: '{info.language}' "
        f"(probabilidad: {info.language_probability:.2%})"
    )

    segments = list(segments_gen)           # materializar el generador
    elapsed = time.time() - t0

    # ── Construir resultado ───────────────────────────────────────────────────
    full_text = " ".join(seg.text.strip() for seg in segments)
    result = {
        "language": info.language,
        "language_probability": info.language_probability,
        "duration_audio_s": info.duration,
        "transcription_time_s": round(elapsed, 2),
        "text": full_text,
        "segments": [
            {
                "start": round(seg.start, 2),
                "end": round(seg.end, 2),
                "text": seg.text.strip(),
            }
            for seg in segments
        ],
    }

    # ── Guardar salida ────────────────────────────────────────────────────────
    os.makedirs(output_dir, exist_ok=True)
    stem = Path(input_path).stem
    json_path = os.path.join(output_dir, f"{stem}_transcription.json")
    txt_path  = os.path.join(output_dir, f"{stem}_transcription.txt")

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    with open(txt_path, "w", encoding="utf-8") as f:
        f.write(full_text)

    print(f"\n[OK] Transcripción completada en {elapsed:.1f}s")
    print(f"[OK] Texto guardado en : {txt_path}")
    print(f"[OK] JSON guardado en  : {json_path}")
    print(f"\n{'─'*60}")
    print(full_text[:500] + ("..." if len(full_text) > 500 else ""))
    print(f"{'─'*60}")

    return result


# ── CLI ───────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Transcripción de video con Whisper")
    parser.add_argument("--input",    required=True,  help="Ruta al video o audio")
    parser.add_argument("--model",    default="small", help="Modelo Whisper (default: small)")
    parser.add_argument("--language", default=None,   help="Idioma (ej. 'es'). Default: auto")
    parser.add_argument("--device",       default="auto", help="cuda | cpu | auto (default: auto)")
    parser.add_argument("--compute_type", default="auto", help="float16 | int8 | int8_float16 | auto (default: auto)")
    parser.add_argument("--output",       default="output", help="Directorio de salida")
    args = parser.parse_args()

    transcribe_video(
        input_path=args.input,
        model_size=args.model,
        language=args.language,
        device=args.device,
        compute_type=args.compute_type,
        output_dir=args.output,
    )
