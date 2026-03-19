import pytest
import subprocess
import json
import sys
from pathlib import Path


def test_extract_audio_creates_wav(sample_wav, base_config, tmp_path):
    """Тест извлечения аудио через subprocess."""
    project_root = Path(__file__).parent.parent
    python_executable = sys.executable
    output_wav = str(tmp_path / "extracted.wav")

    # Создать тестовое видео (MP4 с аудио)
    test_video = str(tmp_path / "test_video.mp4")
    subprocess.run([
        "ffmpeg", "-y", "-f", "lavfi",
        "-i", "sine=frequency=440:duration=3",
        "-ar", "16000", "-ac", "1", test_video
    ], check=True, capture_output=True)

    result = subprocess.run([
        python_executable, "-u", "tools/extract_audio.py",
        test_video,
        "--output", output_wav,
        "--config", "config.yaml"
    ], capture_output=True, text=True, cwd=str(project_root))

    # Отладка: вывести ошибки
    print(f"stdout: {result.stdout}")
    print(f"stderr: {result.stderr}")
    print(f"returncode: {result.returncode}")

    # Проверка что subprocess успешен
    assert result.returncode == 0, f"extract_audio failed. stderr: {result.stderr}"

    # Проверка что WAV создан
    assert Path(output_wav).exists(), f"WAV file not created. stderr: {result.stderr}"

    # Проверка JSON вывода
    output_json = json.loads(result.stdout)
    assert "job_id" in output_json
    assert "audio_path" in output_json
    assert output_json["audio_path"] == output_wav
    assert "duration_seconds" in output_json


def test_transcribe_creates_json(sample_wav, base_config, tmp_path):
    """Тест транскрипции."""
    output_json = str(tmp_path / "transcript.json")
    project_root = Path(__file__).parent.parent
    python_executable = sys.executable

    result = subprocess.run([
        python_executable, "-u", "tools/transcribe.py",
        sample_wav,
        "--model-size", "tiny",
        "--output", output_json,
        "--config", "config.yaml"
    ], capture_output=True, text=True, cwd=str(project_root))
    
    # Отладка: вывести ошибки
    print(f"stdout: {result.stdout}")
    print(f"stderr: {result.stderr}")
    print(f"returncode: {result.returncode}")
    
    # Проверка что файл создан
    assert Path(output_json).exists(), f"File not created. stderr: {result.stderr}"
    
    # Проверка структуры JSON
    with open(output_json, encoding="utf-8") as f:
        data = json.load(f)
    
    assert "meta" in data
    assert "segments" in data
    assert data["meta"]["engine"] == "faster_whisper"
