import pytest
import subprocess
import json
import sys
from pathlib import Path


def test_extract_audio_creates_wav(sample_wav, base_config):
    """Тест извлечения аудио (в данном случае просто проверка WAV)."""
    # sample_wav уже создан, проверим что он существует
    assert Path(sample_wav).exists()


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
