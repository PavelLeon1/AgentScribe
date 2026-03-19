# engines/openai_whisper.py
import os
import tempfile
from pathlib import Path
from .base_engine import BaseEngine


class OpenAIWhisperEngine(BaseEngine):
    """
    Облачный движок OpenAI Whisper API.
    Требует: pip install openai
    Стоимость: $0.006 за минуту аудио.
    Лимит файла: 25 MB → автоматический chunking при превышении.
    """
    MAX_MB = 24

    def __init__(self, config):
        super().__init__(config)
        # Получить api_key
        api_key = config.get("api_keys", {}).get("openai", "").strip()
        if not api_key:
            raise RuntimeError(
                "OpenAI API ключ не найден.\n"
                "Установите переменную окружения OPENAI_API_KEY\n"
                "или добавьте 'openai' в config.yaml → api_keys"
            )

        # Импортировать openai внутри __init__
        from openai import OpenAI
        self.client = OpenAI(api_key=api_key)
        self.model = self.tr.get("cloud_model", "whisper-1")

    def transcribe(self, audio_path, language=None):
        """
        Если файл > MAX_MB — _transcribe_chunked.
        Иначе — _transcribe_single.
        API возвращает verbose_json с segments.
        confidence = 1.0 (API не возвращает logprob).
        """
        file_mb = Path(audio_path).stat().st_size / (1024 * 1024)

        if file_mb > self.MAX_MB:
            return self._transcribe_chunked(audio_path, language)
        else:
            return self._transcribe_single(audio_path, language)

    def _transcribe_single(self, audio_path, language):
        """Транскрипция одного файла."""
        response = self.client.audio.transcriptions.create(
            model=self.model,
            file=open(audio_path, "rb"),
            language=language,
            response_format="verbose_json",
            timestamp_granularities=["segment"],
        )

        result = []
        for seg in response.segments:
            result.append({
                "start": seg.start,
                "end": seg.end,
                "text": seg.text.strip(),
                "confidence": 1.0,
                "speaker": None,
            })
        return result

    def _transcribe_chunked(self, audio_path, language):
        """
        Транскрипция с нарезкой на куски по ~20 MB.
        """
        import soundfile as sf
        import numpy as np

        # Считать аудио
        audio_data, sample_rate = sf.read(audio_path)

        # Размер куска ~20 MB (с запасом)
        # 16kHz, mono, 16-bit = 32 KB/сек
        bytes_per_sec = sample_rate * 2  # 16-bit = 2 bytes
        chunk_seconds = (20 * 1024 * 1024) / bytes_per_sec
        chunk_samples = int(chunk_seconds * sample_rate)
        overlap_samples = int(30 * sample_rate)  # 30 сек перекрытие
        step = chunk_samples - overlap_samples

        all_segments = []

        for i in range(0, len(audio_data), step):
            chunk = audio_data[i:i + chunk_samples]
            if len(chunk) < sample_rate:  # меньше 1 секунды
                break

            # Сохранить кусок
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                temp_path = f.name
                sf.write(temp_path, chunk, sample_rate)

            try:
                segments = self._transcribe_single(temp_path, language)
                time_offset = i / sample_rate

                for seg in segments:
                    all_segments.append({
                        "start": seg["start"] + time_offset,
                        "end": seg["end"] + time_offset,
                        "text": seg["text"],
                        "confidence": seg["confidence"],
                        "speaker": seg["speaker"],
                    })
            finally:
                os.unlink(temp_path)

        # Дедупликация
        return self._deduplicate_segments(all_segments)

    def _deduplicate_segments(self, segments):
        """Удалить дубликаты в overlap зонах."""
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

    def get_engine_info(self) -> dict:
        return {
            "engine": "openai_whisper",
            "model": self.model,
        }
