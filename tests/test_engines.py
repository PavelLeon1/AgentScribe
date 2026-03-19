import pytest
from engines import create_engine


def test_unknown_engine_raises(base_config):
    with pytest.raises(ValueError, match="Неизвестный движок"):
        create_engine("nonexistent", base_config)


def test_openai_missing_key_raises(base_config):
    with pytest.raises(RuntimeError, match="API ключ"):
        create_engine("openai", base_config)


def test_groq_missing_key_raises(base_config):
    with pytest.raises(RuntimeError, match="API ключ"):
        create_engine("groq", base_config)


def test_faster_whisper_creates(base_config):
    engine = create_engine("faster_whisper", base_config)
    info = engine.get_engine_info()
    assert info["engine"] == "faster_whisper"
    assert info["model"] == "tiny"
    assert info["device"] == "cpu"
