# engines/base_engine.py
from abc import ABC, abstractmethod


class BaseEngine(ABC):
    """
    Абстрактный базовый класс для всех движков транскрипции.
    Каждый движок реализует только один метод: transcribe().
    """

    def __init__(self, config: dict):
        self.config = config
        self.tr = config.get("transcription", {})  # удобный алиас

    @abstractmethod
    def transcribe(self, audio_path: str, language: str | None = None) -> list[dict]:
        """
        Транскрибировать аудиофайл.

        Args:
            audio_path: путь к WAV файлу (16kHz, mono)
            language:   "ru", "en", ... или None (автоопределение)

        Returns:
            list of dicts:
            [
              {
                "start":      0.0,    # float, секунды
                "end":        3.52,   # float, секунды
                "text":       "...",  # str, текст сегмента
                "confidence": 0.94,  # float, 0.0–1.0
                "speaker":    None   # str | None, ID спикера
              },
              ...
            ]

        Raises:
            RuntimeError: при любой ошибке транскрипции
        """

    def get_engine_info(self) -> dict:
        """Информация о движке для записи в transcript_raw.json."""
        return {
            "engine": self.__class__.__name__,
            "model": self.tr.get("model_size", "unknown"),
        }

    def _deduplicate_segments(self, segments: list[dict]) -> list[dict]:
        """
        Удалить дубликаты в overlap зонах.
        Сравнивать текст через strip().lower().
        """
        if not segments:
            return []

        segments.sort(key=lambda s: s["start"])
        result = []
        seen_texts = set()

        for seg in segments:
            text_key = seg["text"].strip().lower()
            if text_key in seen_texts:
                continue
            seen_texts.add(text_key)
            result.append(seg)

        return result
