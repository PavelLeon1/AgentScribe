# engines/__init__.py
from .base_engine import BaseEngine


def create_engine(engine_name: str, config: dict) -> BaseEngine:
    """
    Фабрика движков.

    Импорты делаются внутри блоков if — чтобы отсутствие пакета
    не роняло весь модуль, а только конкретный движок.
    """
    if engine_name == "faster_whisper":
        from .faster_whisper import FasterWhisperEngine
        return FasterWhisperEngine(config)

    elif engine_name == "whisperx":
        from .whisperx_engine import WhisperXEngine
        return WhisperXEngine(config)

    elif engine_name == "openai":
        from .openai_whisper import OpenAIWhisperEngine
        return OpenAIWhisperEngine(config)

    elif engine_name == "groq":
        from .groq_whisper import GroqWhisperEngine
        return GroqWhisperEngine(config)

    else:
        available = ["faster_whisper", "whisperx", "openai", "groq"]
        raise ValueError(
            f"Неизвестный движок: '{engine_name}'\n"
            f"Доступные: {', '.join(available)}"
        )


__all__ = ["BaseEngine", "create_engine"]
