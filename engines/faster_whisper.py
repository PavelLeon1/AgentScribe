# engines/faster_whisper.py
import os
import tempfile
from pathlib import Path
from .base_engine import BaseEngine


class FasterWhisperEngine(BaseEngine):
    """Локальный движок faster-whisper."""

    _model = None       # синглтон: модель загружается один раз
    _model_key = None   # для инвалидации при смене размера/устройства

    def __init__(self, config):
        super().__init__(config)
        self.model_size = self.tr.get("model_size", "large-v3")
        self.device = self.tr.get("device", "auto")
        self.beam_size = self.tr.get("beam_size", 5)
        self.chunk_mins = self.tr.get("chunk_size_minutes", 10)

    @property
    def model(self):
        """Lazy-load: создать модель при первом обращении, переиспользовать далее."""
        key = f"{self.model_size}:{self.device}"
        if self._model is None or self._model_key != key:
            from faster_whisper import WhisperModel
            self._model = WhisperModel(self.model_size, device=self.device)
            self._model_key = key
        return self._model

    def transcribe(self, audio_path, language=None):
        """
        Если файл длиннее chunk_mins — вызвать _transcribe_chunked.
        Иначе — _transcribe_full.
        Фильтровать сегменты с avg_logprob < -1.0.
        Конвертировать avg_logprob → confidence: exp(min(0, avg_logprob + 1))
        """
        import math
        # Получить длительность аудио через ffprobe
        import ffmpeg
        try:
            probe = ffmpeg.probe(audio_path)
            duration = float(probe["format"].get("duration", 0))
        except Exception:
            duration = 0

        # Если длиннее chunk_mins — chunking
        if duration > self.chunk_mins * 60:
            segments = self._transcribe_chunked(audio_path, language)
        else:
            segments = self._transcribe_full(audio_path, language)

        # Фильтрация и конвертация confidence
        result = []
        for seg in segments:
            logprob = seg.get("avg_logprob", 0)
            # Фильтр плохих сегментов
            if logprob < -1.0:
                continue
            # Конвертация: exp(min(0, avg_logprob + 1)) → 0..1
            confidence = math.exp(min(0, logprob + 1))
            result.append({
                "start": seg["start"],
                "end": seg["end"],
                "text": seg["text"].strip(),
                "confidence": round(confidence, 3),
                "speaker": None,
            })
        return result

    def _transcribe_full(self, audio_path, language):
        """Транскрипция всего файла целиком."""
        segments, info = self.model.transcribe(
            audio_path,
            language=language,
            beam_size=self.beam_size,
            vad_filter=True,
        )
        result = []
        for seg in segments:
            result.append({
                "start": seg.start,
                "end": seg.end,
                "text": seg.text,
                "avg_logprob": seg.avg_logprob,
            })
        return result

    def _transcribe_chunked(self, audio_path, language):
        """
        Транскрипция с нарезкой на куски.
        1. Считать аудио через soundfile
        2. Нарезать на куски по chunk_mins минут с перекрытием 30 сек
        3. Каждый кусок сохранить во temp/, транскрибировать
        4. Прибавить offset к таймкодам каждого куска
        5. Дедуплицировать сегменты в зоне overlap
        6. Вернуть объединённый list[dict]
        """
        import soundfile as sf
        import numpy as np

        # Считать аудио
        audio_data, sample_rate = sf.read(audio_path)

        # Параметры нарезки
        chunk_samples = int(self.chunk_mins * 60 * sample_rate)
        overlap_samples = int(30 * sample_rate)
        step = chunk_samples - overlap_samples

        all_segments = []
        offset = 0.0

        for i in range(0, len(audio_data), step):
            chunk = audio_data[i:i + chunk_samples]
            if len(chunk) < sample_rate:  # меньше 1 секунды — пропустить
                break

            # Сохранить кусок во временный файл
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                temp_path = f.name
                sf.write(temp_path, chunk, sample_rate)

            try:
                # Транскрибировать кусок
                segments, info = self.model.transcribe(
                    temp_path,
                    language=language,
                    beam_size=self.beam_size,
                    vad_filter=True,
                )

                # Добавить offset к таймкодам
                time_offset = i / sample_rate
                for seg in segments:
                    all_segments.append({
                        "start": seg.start + time_offset,
                        "end": seg.end + time_offset,
                        "text": seg.text,
                        "avg_logprob": seg.avg_logprob,
                    })
            finally:
                os.unlink(temp_path)

        # Дедупликация в overlap зонах
        return self._deduplicate_segments(all_segments)

    def _deduplicate_segments(self, segments):
        """
        Удалить дубликаты в overlap зонах.
        Сравнивать текст через strip().lower().
        """
        if not segments:
            return []

        # Сортировать по start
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
            "engine": "faster_whisper",
            "model": self.model_size,
            "device": self.device,
        }
