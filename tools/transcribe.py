#!/usr/bin/env python3
"""
Инструмент 2: Транскрипция аудио.
Использование: python tools/transcribe.py audio.wav [--engine groq]
"""
import argparse
import json
import sys
import os
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent))

from utils import load_config, format_timestamp, format_duration
from engines import create_engine


def enrich_segments(raw_segments: list[dict]) -> list[dict]:
    """
    Добавить к каждому сегменту поля id, start_formatted, end_formatted.
    Нормализовать confidence в диапазон 0.0–1.0.
    Убедиться что поле speaker присутствует (None если нет).
    """
    result = []
    for i, seg in enumerate(raw_segments):
        result.append({
            "id": i,
            "start": seg["start"],
            "end": seg["end"],
            "start_formatted": format_timestamp(seg["start"]),
            "end_formatted": format_timestamp(seg["end"]),
            "text": seg["text"].strip(),
            "confidence": round(min(1.0, max(0.0, seg.get("confidence", 1.0))), 3),
            "speaker": seg.get("speaker", None),
        })
    return result


def build_output(segments, engine_info, language, lang_prob, audio_path) -> dict:
    """Собрать финальный словарь transcript_raw.json."""
    total = segments[-1]["end"] if segments else 0.0
    return {
        "meta": {
            "engine": engine_info.get("engine", "unknown"),
            "model": engine_info.get("model", "unknown"),
            "language": language,
            "language_probability": round(lang_prob, 3),
            "total_duration_seconds": round(total, 2),
            "total_duration_formatted": format_duration(total),
            "audio_path": str(audio_path),
            "created_at": datetime.now().isoformat(timespec="seconds"),
        },
        "segments": segments,
    }


def main():
    parser = argparse.ArgumentParser(description="Транскрипция аудио")
    parser.add_argument("audio_path", help="Путь к WAV файлу")
    parser.add_argument("--engine", help="Движок (переопределяет config.yaml)")
    parser.add_argument("--model-size", dest="model_size", help="Размер модели")
    parser.add_argument("--language", help="Язык или пусто = авто")
    parser.add_argument("--output", help="Путь для сохранения JSON")
    parser.add_argument("--config", default="config.yaml")
    args = parser.parse_args()

    config = load_config(args.config)

    # Применить флаги CLI поверх конфига
    if args.engine:
        config["transcription"]["engine"] = args.engine
    if args.model_size:
        config["transcription"]["model_size"] = args.model_size

    engine_name = config["transcription"]["engine"]
    language = args.language if args.language is not None \
        else (config["transcription"].get("language") or None)

    # Создать движок и транскрибировать
    print(f"  Движок: {engine_name}", file=sys.stderr)
    print(f"  Файл:   {args.audio_path}", file=sys.stderr)

    engine = create_engine(engine_name, config)
    raw = engine.transcribe(args.audio_path, language=language)

    # Определить output path
    if args.output:
        out_path = args.output
    else:
        audio_dir = Path(args.audio_path).parent
        out_path = str(audio_dir / "transcript_raw.json")

    segments = enrich_segments(raw)
    data = build_output(segments, engine.get_engine_info(),
                        language or "auto", 1.0, args.audio_path)

    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    # Сводка в stderr
    m = data["meta"]
    print(f"\n✓ Транскрипция завершена", file=sys.stderr)
    print(f"  Движок:    {m['engine']} {m['model']}", file=sys.stderr)
    print(f"  Язык:      {m['language']}", file=sys.stderr)
    print(f"  Сегментов: {len(segments)}", file=sys.stderr)
    print(f"  Длина:     {m['total_duration_formatted']}", file=sys.stderr)

    # Путь в stdout (для машинного чтения)
    print(out_path)


if __name__ == "__main__":
    main()
