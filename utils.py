# utils.py
import yaml
import os
import uuid
from pathlib import Path


def load_config(config_path: str = "config.yaml") -> dict:
    """
    Загрузить конфиг из YAML файла.
    API ключи из переменных окружения имеют приоритет над config.yaml.
    """
    with open(config_path, encoding="utf-8") as f:
        config = yaml.safe_load(f)

    # Переменные окружения переопределяют config.yaml
    env_map = {
        "openai":     "OPENAI_API_KEY",
        "groq":       "GROQ_API_KEY",
        "assemblyai": "ASSEMBLYAI_API_KEY",
    }
    for name, env_var in env_map.items():
        value = os.environ.get(env_var, "").strip()
        if value:
            config.setdefault("api_keys", {})[name] = value

    return config


def format_duration(seconds: float) -> str:
    """3610.5 → '1:00:10'"""
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    return f"{h}:{m:02d}:{s:02d}"


def format_timestamp(seconds: float) -> str:
    """3610.5 → '01:00:10'  (с ведущим нулём у часов)"""
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def format_srt_timestamp(seconds: float) -> str:
    """3610.5 → '01:00:10,500'  (формат SRT)"""
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    ms = int(round((seconds % 1) * 1000))
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def make_job_id() -> str:
    """Генерирует короткий 8-символьный уникальный ID."""
    return str(uuid.uuid4())[:8]


def make_output_dir(base_dir: str, job_id: str) -> Path:
    """Создаёт директорию output/{job_id}/ и возвращает Path."""
    path = Path(base_dir) / job_id
    path.mkdir(parents=True, exist_ok=True)
    return path
