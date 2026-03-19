# 🛠️ VideoScribe AI — Пошаговый план разработки (v2)

> Читай шаги последовательно. Каждый шаг — атомарная задача с чётким результатом.  
> Перед началом шага — прочитай его полностью. После завершения — отметь `[x]`.

---

## 📋 Чеклист прогресса

```
[ ] Шаг 0:  Подготовка окружения
[ ] Шаг 1:  Структура проекта и config.yaml
[ ] Шаг 2:  utils.py — общие утилиты
[ ] Шаг 3:  BaseEngine + EngineFactory
[ ] Шаг 4:  Движок faster-whisper
[ ] Шаг 5:  Движок OpenAI Whisper API
[ ] Шаг 6:  Движок Groq API
[ ] Шаг 7:  Движок WhisperX (опционально)
[ ] Шаг 8:  tools/extract_audio.py
[ ] Шаг 9:  tools/transcribe.py
[ ] Шаг 10: Тесты
[ ] Шаг 11: README.md + финальная проверка
```

---

## 🔧 Шаг 0: Подготовка окружения

### Задача
Убедиться что системные зависимости установлены, создать виртуальное окружение.

### Действия

```bash
# 1. Проверить Python (нужен 3.11+)
python --version

# 2. Проверить FFmpeg
ffmpeg -version | head -1
ffprobe -version | head -1
# Если не установлен:
# Ubuntu:  sudo apt install ffmpeg
# macOS:   brew install ffmpeg
# Windows: winget install ffmpeg

# 3. Создать venv
python -m venv .venv
source .venv/bin/activate   # Linux/macOS
# .venv\Scripts\activate    # Windows

# 4. Установить зависимости
pip install ffmpeg-python PyYAML faster-whisper
pip install pytest ruff
```

### Критерий завершения
```bash
python -c "import ffmpeg; import yaml; import faster_whisper; print('OK')"
ffmpeg -version  # без ошибок
```

---

## 📁 Шаг 1: Структура проекта и config.yaml

### Задача
Создать все директории и конфигурационный файл.

### 1.1 Создать директории
```bash
mkdir -p .qwen/skills
mkdir -p tools engines tests output temp
touch engines/__init__.py
touch tests/__init__.py
```

### 1.2 Проверить что .qwen уже содержит нужные файлы
```
.qwen/
  settings.json               ← должен существовать
  QWEN.md                     ← должен существовать
  skills/
    TRANSCRIPTION_SKILL.md    ← должен существовать
```

Если файлов нет — скопировать из репозитория или создать по спецификации.

### 1.3 Создать `config.yaml` в корне проекта

Скопировать содержимое из `PROJECT_SPEC.md §7` в файл `config.yaml`.

Проверить корректность:
```bash
python -c "import yaml; yaml.safe_load(open('config.yaml')); print('YAML valid')"
```

### 1.4 Создать `requirements.txt`
```
ffmpeg-python>=0.2.0
PyYAML>=6.0
faster-whisper>=1.0.3
pytest>=8.2.0
ruff>=0.4.0
```

### Критерий завершения
```
корень/
├── .qwen/settings.json        ✓
├── .qwen/QWEN.md              ✓
├── .qwen/skills/TRANSCRIPTION_SKILL.md  ✓
├── config.yaml                ✓
├── requirements.txt           ✓
├── tools/                     ✓ (пустая)
├── engines/__init__.py        ✓
└── tests/__init__.py          ✓
```

---

## 🔩 Шаг 2: `utils.py` — общие утилиты

### Задача
Создать файл с утилитами, которые используются в обоих инструментах. Не дублировать этот код нигде.

### Файл: `utils.py` в корне проекта [~80 строк]

```python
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
```

### Критерий завершения
```bash
python -c "
from utils import format_timestamp, format_srt_timestamp, format_duration
assert format_timestamp(3610.5) == '01:00:10'
assert format_srt_timestamp(3.5) == '00:00:03,500'
assert format_duration(3610.5) == '1:00:10'
print('utils.py OK')
"
```

---

## 🏗️ Шаг 3: BaseEngine + EngineFactory

### Файл: `engines/base_engine.py` [~60 строк]

```python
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
```

### Файл: `engines/__init__.py` [~50 строк]

```python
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
```

### Критерий завершения
```bash
python -c "from engines import create_engine, BaseEngine; print('OK')"
python -c "
from engines import create_engine
import yaml
cfg = yaml.safe_load(open('config.yaml'))
try:
    create_engine('nonexistent', cfg)
except ValueError as e:
    print('ValueError OK:', str(e)[:40])
"
```

---

## 🎤 Шаг 4: Движок faster-whisper

### Файл: `engines/faster_whisper.py` [~120 строк]

**Что реализовать:**

```python
class FasterWhisperEngine(BaseEngine):
    """Локальный движок faster-whisper."""
    
    _model = None       # синглтон: модель загружается один раз
    _model_key = None   # для инвалидации при смене размера/устройства
    
    def __init__(self, config):
        super().__init__(config)
        self.model_size  = self.tr.get("model_size", "large-v3")
        self.device      = self.tr.get("device", "auto")
        self.beam_size   = self.tr.get("beam_size", 5)
        self.chunk_mins  = self.tr.get("chunk_size_minutes", 10)
    
    @property
    def model(self):
        """Lazy-load: создать модель при первом обращении, переиспользовать далее."""
        ...
    
    def transcribe(self, audio_path, language=None):
        """
        Если файл длиннее chunk_mins — вызвать _transcribe_chunked.
        Иначе — _transcribe_full.
        Фильтровать сегменты с avg_logprob < -1.0.
        Конвертировать avg_logprob → confidence: exp(min(0, avg_logprob + 1))
        """
        ...
    
    def _transcribe_full(self, audio_path, language):
        """
        segments, info = self.model.transcribe(
            audio_path,
            language=language,
            beam_size=self.beam_size,
            vad_filter=True,
        )
        Вернуть list[dict] из сегментов.
        """
        ...
    
    def _transcribe_chunked(self, audio_path, language):
        """
        1. Считать аудио через soundfile
        2. Нарезать на куски по chunk_mins минут с перекрытием 30 сек
        3. Каждый кусок сохранить во temp/, транскрибировать
        4. Прибавить offset к таймкодам каждого куска
        5. Дедуплицировать сегменты в зоне overlap (сравнение текста strip().lower())
        6. Вернуть объединённый list[dict]
        """
        ...
    
    def get_engine_info(self):
        return {"engine": "faster_whisper", "model": self.model_size, "device": self.device}
```

**Установка зависимости для chunking:**
```bash
pip install soundfile
```

### Критерий завершения
```bash
python -c "
import yaml
from engines import create_engine
cfg = yaml.safe_load(open('config.yaml'))
e = create_engine('faster_whisper', cfg)
print('Engine info:', e.get_engine_info())
"
```

---

## ☁️ Шаг 5: Движок OpenAI Whisper API

### Файл: `engines/openai_whisper.py` [~90 строк]

**Что реализовать:**

```python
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
        # Получить api_key, если нет — RuntimeError с инструкцией
        # Импортировать openai внутри __init__ (не в заголовке файла!)
        ...
    
    def transcribe(self, audio_path, language=None):
        """
        Если файл > MAX_MB — _transcribe_chunked.
        Иначе — _transcribe_single.
        API возвращает verbose_json с segments.
        confidence = 1.0 (API не возвращает logprob).
        """
        ...
    
    def _transcribe_single(self, audio_path, language):
        """
        response = self.client.audio.transcriptions.create(
            model=self.model,
            file=open(audio_path, "rb"),
            language=language,
            response_format="verbose_json",
            timestamp_granularities=["segment"],
        )
        Конвертировать response.segments → list[dict]
        """
        ...
```

### Критерий завершения
```bash
# Без API ключа должна быть RuntimeError с инструкцией, не голый traceback
python -c "
import yaml
from engines import create_engine
cfg = yaml.safe_load(open('config.yaml'))
cfg['api_keys'] = {}  # убрать ключи
try:
    create_engine('openai', cfg)
except RuntimeError as e:
    print('RuntimeError OK:', str(e)[:60])
"
```

---

## ⚡ Шаг 6: Движок Groq API

### Файл: `engines/groq_whisper.py` [~90 строк]

**Что реализовать:**

```python
class GroqWhisperEngine(BaseEngine):
    """
    Облачный движок Groq.
    Требует: pip install groq
    Бесплатно: 7200 сек/сутки. Быстрее OpenAI в ~3-5×.
    Модель по умолчанию: whisper-large-v3-turbo
    Лимит файла: 25 MB.
    """
    MAX_MB = 24
    
    def __init__(self, config):
        super().__init__(config)
        # Получить api_key → RuntimeError если нет (с ссылкой на console.groq.com)
        # Дефолтная модель: whisper-large-v3-turbo
        # Импортировать groq внутри __init__
        ...
    
    def transcribe(self, audio_path, language=None):
        """
        Groq API совместим с OpenAI.
        Логика аналогична OpenAIWhisperEngine.
        При превышении MAX_MB — chunking.
        """
        ...
```

### Критерий завершения
Аналогичен Шагу 5 — без ключа должен быть понятный `RuntimeError`.

---

## 🎭 Шаг 7: Движок WhisperX (опционально)

> Реализовать только если нужна диаризация спикеров.  
> Пропусти этот шаг если не планируешь разделение по спикерам.

### Файл: `engines/whisperx_engine.py` [~130 строк]

```python
class WhisperXEngine(BaseEngine):
    """
    Локальный WhisperX с диаризацией спикеров.
    Требует: pip install whisperx
    Диаризация бесплатна, но нужен HuggingFace token.
    Без токена — работает без диаризации (speaker=None).
    """
    
    def __init__(self, config):
        super().__init__(config)
        self.model_size = self.tr.get("model_size", "large-v3")
        self.device = self.tr.get("device", "cpu")
        self.hf_token = config.get("api_keys", {}).get("huggingface", "")
        self.enable_diarization = bool(self.hf_token)
    
    def transcribe(self, audio_path, language=None):
        """
        1. import whisperx
        2. model = whisperx.load_model(self.model_size, self.device)
        3. result = model.transcribe(audio_path, batch_size=16)
        4. align_model, metadata = whisperx.load_align_model(language, self.device)
        5. result = whisperx.align(result["segments"], align_model, metadata, audio_path, self.device)
        6. Если enable_diarization:
              diarize_model = whisperx.DiarizationPipeline(use_auth_token=self.hf_token)
              diarize_segments = diarize_model(audio_path)
              result = whisperx.assign_word_speakers(diarize_segments, result)
        7. Конвертировать в list[dict] с полем speaker
        """
        ...
```

---

## 🔊 Шаг 8: `tools/extract_audio.py`

### Файл: `tools/extract_audio.py` [~120 строк]

**Структура файла:**

```python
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
    
    config   = load_config(args.config)
    job_id   = args.job_id or make_job_id()
    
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
        denoise=args.denoise   or config["audio"]["noise_reduction"],
    )
    
    result = {
        "job_id":             job_id,
        "audio_path":         output_path,
        "duration_seconds":   round(meta["duration"], 2),
        "duration_formatted": format_duration(meta["duration"]),
        "video_format":       meta["format"],
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
```

### Критерий завершения
```bash
# Создать тестовое видео
ffmpeg -y -f lavfi -i "sine=frequency=440:duration=5" \
       -f lavfi -i "color=black:size=320x240:duration=5" \
       -shortest test_video.mp4

python tools/extract_audio.py test_video.mp4
# Вывод: JSON с job_id, audio_path, duration_seconds
ls output/  # появилась папка с audio.wav
```

---

## 📝 Шаг 9: `tools/transcribe.py`

### Файл: `tools/transcribe.py` [~180 строк]

**Структура файла:**

```python
#!/usr/bin/env python3
"""
Инструмент 2: Транскрипция аудио.
Использование: python tools/transcribe.py audio.wav [--engine groq]
"""
import argparse
import json
import sys
import os
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent))

from utils import load_config, format_timestamp, format_duration
from engines import create_engine


def enrich_segments(raw_segments: list[dict]) -> list[dict]:
    """
    Добавить к каждому сегменту поля id, start_formatted, end_formatted.
    Нормализовать confidence в диапазон 0.0–1.0.
    Убедиться что поле speaker присутствует (None если нет).
    """
    result = []
    for i, seg in enumerate(raw_segments):
        result.append({
            "id":              i,
            "start":           seg["start"],
            "end":             seg["end"],
            "start_formatted": format_timestamp(seg["start"]),
            "end_formatted":   format_timestamp(seg["end"]),
            "text":            seg["text"].strip(),
            "confidence":      round(min(1.0, max(0.0, seg.get("confidence", 1.0))), 3),
            "speaker":         seg.get("speaker", None),
        })
    return result


def build_output(segments, engine_info, language, lang_prob, audio_path) -> dict:
    """Собрать финальный словарь transcript_raw.json."""
    total = segments[-1]["end"] if segments else 0.0
    return {
        "meta": {
            "engine":                    engine_info.get("engine", "unknown"),
            "model":                     engine_info.get("model", "unknown"),
            "language":                  language,
            "language_probability":      round(lang_prob, 3),
            "total_duration_seconds":    round(total, 2),
            "total_duration_formatted":  format_duration(total),
            "audio_path":                str(audio_path),
            "created_at":                datetime.now().isoformat(timespec="seconds"),
        },
        "segments": segments,
    }


def main():
    parser = argparse.ArgumentParser(description="Транскрипция аудио")
    parser.add_argument("audio_path", help="Путь к WAV файлу")
    parser.add_argument("--engine",     help="Движок (переопределяет config.yaml)")
    parser.add_argument("--model-size", dest="model_size", help="Размер модели")
    parser.add_argument("--language",   help="Язык или пусто = авто")
    parser.add_argument("--output",     help="Путь для сохранения JSON")
    parser.add_argument("--config",     default="config.yaml")
    args = parser.parse_args()
    
    config = load_config(args.config)
    
    # Применить флаги CLI поверх конфига
    if args.engine:
        config["transcription"]["engine"] = args.engine
    if args.model_size:
        config["transcription"]["model_size"] = args.model_size
    
    engine_name = config["transcription"]["engine"]
    language    = args.language if args.language is not None \
                  else (config["transcription"].get("language") or None)
    
    # Создать движок и транскрибировать
    print(f"  Движок: {engine_name}", file=sys.stderr)
    print(f"  Файл:   {args.audio_path}", file=sys.stderr)
    
    engine = create_engine(engine_name, config)
    raw    = engine.transcribe(args.audio_path, language=language)
    
    # Определить output path
    if args.output:
        out_path = args.output
    else:
        audio_dir = Path(args.audio_path).parent
        out_path  = str(audio_dir / "transcript_raw.json")
    
    segments = enrich_segments(raw)
    data     = build_output(segments, engine.get_engine_info(),
                            language or "auto", 1.0, args.audio_path)
    
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    
    # Сводка в stderr
    m = data["meta"]
    print(f"\n✓ Транскрипция завершена",                            file=sys.stderr)
    print(f"  Движок:    {m['engine']} {m['model']}",               file=sys.stderr)
    print(f"  Язык:      {m['language']}",                          file=sys.stderr)
    print(f"  Сегментов: {len(segments)}",                          file=sys.stderr)
    print(f"  Длина:     {m['total_duration_formatted']}",          file=sys.stderr)
    
    # Путь в stdout (для машинного чтения)
    print(out_path)


if __name__ == "__main__":
    main()
```

### Критерий завершения
```bash
# Использовать audio.wav из Шага 8
python tools/transcribe.py output/{job_id}/audio.wav --engine faster_whisper --model-size tiny

# В stderr: сводка с количеством сегментов
# В stdout: путь к transcript_raw.json
# Проверить JSON:
python -m json.tool output/{job_id}/transcript_raw.json | head -30
```

---

## 🧪 Шаг 10: Тесты

### `tests/conftest.py`

```python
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
    cfg["transcription"]["device"]     = "cpu"
    cfg["transcription"]["language"]   = "en"
    cfg["api_keys"] = {}
    return cfg
```

### `tests/test_engines.py`

```python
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


def test_faster_whisper_transcribes(sample_wav, base_config):
    engine = create_engine("faster_whisper", base_config)
    segs = engine.transcribe(sample_wav)
    assert isinstance(segs, list)
    for s in segs:
        assert "start"  in s
        assert "end"    in s
        assert "text"   in s
        assert 0.0 <= s.get("confidence", 1.0) <= 1.0
```

### `tests/test_tools.py`

```python
from utils import format_timestamp, format_srt_timestamp, format_duration


def test_format_timestamp():
    assert format_timestamp(0.0)    == "00:00:00"
    assert format_timestamp(3610.5) == "01:00:10"
    assert format_timestamp(65.0)   == "00:01:05"


def test_format_srt_timestamp():
    assert format_srt_timestamp(3.5)    == "00:00:03,500"
    assert format_srt_timestamp(3610.5) == "01:00:10,500"


def test_format_duration():
    assert format_duration(3610.5) == "1:00:10"
    assert format_duration(65.0)   == "0:01:05"
```

### Запуск
```bash
pytest tests/ -v
```

### Критерий завершения
- Все тесты в `test_tools.py` проходят
- Все тесты в `test_engines.py` проходят (облачные движки падают с `RuntimeError`, не крашем)

---

## 📚 Шаг 11: README.md + финальная проверка

### `README.md`

```markdown
# VideoScribe AI

Конвейер транскрипции видео. Два CLI-инструмента + Qwen выполняет редактуру и анализ.

## Требования
- Python 3.11+
- FFmpeg (`brew install ffmpeg` / `sudo apt install ffmpeg`)

## Установка
pip install -r requirements.txt

## Настройка движка
Изменить в config.yaml:
  transcription:
    engine: faster_whisper   # или groq, openai, whisperx

## Использование (в сессии Qwen)
Qwen читает .qwen/QWEN.md и .qwen/skills/TRANSCRIPTION_SKILL.md.
Скажи: "транскрибируй video.mp4"

## Использование (напрямую из CLI)
python tools/extract_audio.py video.mp4
python tools/transcribe.py output/{job_id}/audio.wav

## Добавить свой движок
1. Создать engines/my_engine.py, унаследоваться от BaseEngine
2. Реализовать transcribe() → list[dict]
3. Добавить в create_engine() в engines/__init__.py
```

### Финальный чеклист
```bash
# 1. Линтинг
ruff check engines/ tools/ utils.py

# 2. Тесты
pytest tests/ -v

# 3. Полный smoke-test
ffmpeg -y -f lavfi -i "sine=frequency=440:duration=10" \
       -f lavfi -i "color=black:size=320x240:duration=10" \
       -shortest smoke_test.mp4

python tools/extract_audio.py smoke_test.mp4
# Скопировать job_id из вывода, подставить ниже:
python tools/transcribe.py output/{job_id}/audio.wav --engine faster_whisper --model-size tiny

# 4. Проверить структуру вывода
python -m json.tool output/{job_id}/transcript_raw.json

# 5. Проверить что движки без ключей дают понятные ошибки
python tools/transcribe.py output/{job_id}/audio.wav --engine groq 2>&1 | head -5
python tools/transcribe.py output/{job_id}/audio.wav --engine openai 2>&1 | head -5
```

---

## ⚠️ Правила для агента-разработчика

1. **Файлы ≤ 200 строк** — это набор маленьких инструментов, не фреймворк
2. **Читай файл перед редактированием** — через `ReadFileTool` или `filesystem` MCP
3. **Используй `sequential-thinking`** для алгоритма chunking (Шаг 4)
4. **Импорты SDK только внутри методов** — не в заголовке файла
5. **Ошибки всегда с инструкцией** — пользователь должен понять что делать
6. **stdout = данные, stderr = прогресс** — не смешивать
7. **`utils.py` — единое место** — не копировать `format_timestamp` в каждый файл
8. **После каждого движка** — `pytest tests/test_engines.py -v`
9. **`.qwen/` не трогать** — эти файлы уже готовы
