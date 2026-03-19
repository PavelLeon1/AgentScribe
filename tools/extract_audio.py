#!/usr/bin/env python3
"""
Инструмент 1: Извлечение аудио из видео.
Использование: python tools/extract_audio.py video.mp4 [--normalize] [--denoise]
"""
import argparse
import json
import sys
import os
from pathlib import Path

# Добавить корень проекта в sys.path (чтобы найти utils.py)
sys.path.insert(0, str(Path(__file__).parent.parent))

from utils import load_config, format_duration, make_job_id, make_output_dir


def probe_video(video_path: str) -> dict:
    """
    Получить метаданные через ffprobe.
    Если файл не существует → print stderr + sys.exit(1)
    Если нет аудио → print stderr + sys.exit(2)
    Вернуть: {"duration": float, "has_audio": bool, "format": str}
    """
    import ffmpeg

    if not Path(video_path).exists():
        print(f"Ошибка: файл не найден: {video_path}", file=sys.stderr)
        sys.exit(1)

    try:
        probe = ffmpeg.probe(video_path)
    except ffmpeg.Error as e:
        print(f"Ошибка ffprobe: {e.stderr.decode()}", file=sys.stderr)
        sys.exit(1)

    # Найти аудиопоток среди всех потоков
    audio_streams = [s for s in probe["streams"] if s["codec_type"] == "audio"]
    if not audio_streams:
        print(f"Ошибка: в файле нет аудиодорожки: {video_path}", file=sys.stderr)
        sys.exit(2)

    duration = float(probe["format"].get("duration", 0))
    fmt = probe["format"]["format_name"].split(",")[0]
    return {"duration": duration, "has_audio": True, "format": fmt}


def extract_audio(video_path: str, output_path: str,
                  normalize: bool = False, denoise: bool = False) -> str:
    """
    Извлечь аудио через ffmpeg: 16kHz, mono, 16-bit PCM.
    Опционально: loudnorm и/или anlmdn фильтры.
    При ошибке FFmpeg → print stderr + sys.exit(3)
    """
    import ffmpeg

    stream = ffmpeg.input(video_path)

    # Собрать строку фильтров
    filters = []
    if normalize:
        filters.append("loudnorm=I=-16:TP=-1.5:LRA=11")
    if denoise:
        filters.append("anlmdn")

    audio = stream.audio
    if filters:
        audio = audio.filter("aformat").filter(",".join(filters))

    try:
        (
            audio
            .output(output_path, ar=16000, ac=1, sample_fmt="s16")
            .overwrite_output()
            .run(capture_stdout=True, capture_stderr=True)
        )
    except ffmpeg.Error as e:
        print(f"Ошибка FFmpeg:\n{e.stderr.decode()}", file=sys.stderr)
        sys.exit(3)

    return output_path


def main():
    parser = argparse.ArgumentParser(description="Извлечение аудио из видео")
    parser.add_argument("video_path", help="Путь к видеофайлу")
    parser.add_argument("--output", help="Путь для сохранения WAV")
    parser.add_argument("--normalize", action="store_true")
    parser.add_argument("--denoise", action="store_true")
    parser.add_argument("--job-id", dest="job_id", help="ID задания")
    parser.add_argument("--config", default="config.yaml")
    args = parser.parse_args()

    config = load_config(args.config)
    job_id = args.job_id or make_job_id()

    if args.output:
        output_path = args.output
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    else:
        out_dir = make_output_dir(config["paths"]["output_dir"], job_id)
        output_path = str(out_dir / "audio.wav")

    meta = probe_video(args.video_path)

    extract_audio(
        args.video_path, output_path,
        normalize=args.normalize or config["audio"]["normalize"],
        denoise=args.denoise or config["audio"]["noise_reduction"],
    )

    result = {
        "job_id": job_id,
        "audio_path": output_path,
        "duration_seconds": round(meta["duration"], 2),
        "duration_formatted": format_duration(meta["duration"]),
        "video_format": meta["format"],
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
