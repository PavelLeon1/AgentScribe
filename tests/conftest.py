import pytest
import subprocess
from pathlib import Path
import yaml


@pytest.fixture(scope="session")
def sample_wav(tmp_path_factory):
    """Создать тестовый WAV 16kHz 5 секунд."""
    path = tmp_path_factory.mktemp("audio") / "sample.wav"
    subprocess.run([
        "ffmpeg", "-y", "-f", "lavfi",
        "-i", "sine=frequency=440:duration=5",
        "-ar", "16000", "-ac", "1", str(path)
    ], check=True, capture_output=True)
    return str(path)


@pytest.fixture
def base_config():
    cfg = yaml.safe_load(open("config.yaml"))
    cfg["transcription"]["model_size"] = "tiny"
    cfg["transcription"]["device"] = "cpu"
    cfg["transcription"]["language"] = "en"
    cfg["api_keys"] = {}
    return cfg
