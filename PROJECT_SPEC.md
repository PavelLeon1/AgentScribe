# 🎬 VideoScribe AI — Спецификация проекта (v2)

> Qwen сам выполняет редактуру и анализ.  
> Код нужен только для двух инструментов: FFmpeg и транскрипция.  
> Движок транскрипции — полностью сменный.

---

## 1. Концепция и модель работы

### Полный пайплайн

```
Пользователь открывает новую сессию Qwen
          ↓
"транскрибируй /path/to/video.mp4"
          ↓
Qwen читает .qwen/skills/TRANSCRIPTION_SKILL.md
          ↓
  ┌─────────────────────────────────────────┐
  │  ShellTool:                             │
  │  python tools/extract_audio.py          │
  │  video.mp4 → output/{id}/audio.wav      │
  └─────────────────────────────────────────┘
          ↓
  ┌─────────────────────────────────────────┐
  │  ShellTool:                             │
  │  python tools/transcribe.py             │
  │  audio.wav → output/{id}/              │
  │              transcript_raw.json        │
  └─────────────────────────────────────────┘
          ↓
  ┌─────────────────────────────────────────┐
  │  ReadFileTool:                          │
  │  Qwen читает transcript_raw.json        │
  └─────────────────────────────────────────┘
          ↓
  ┌─────────────────────────────────────────┐
  │  Qwen сам (без внешнего API):           │
  │  A. Редактирует текст                   │
  │  B. Пишет резюме, тезисы, оглавление    │
  │  C. Записывает файлы через WriteFileTool│
  └─────────────────────────────────────────┘
          ↓
output/{id}/transcript_clean.txt
output/{id}/transcript_clean.srt
output/{id}/report.md
```

### Принципиальное разделение
| Что | Кто делает | Как |
|---|---|---|
| Извлечение аудио | `extract_audio.py` | FFmpeg |
| Транскрипция речи в текст | `transcribe.py` | Сменный движок |
| Редактура, анализ, отчёт | **Qwen** | Своим интеллектом, без API |

---

## 2. Структура файлов проекта

> **Правило**: ни один файл не превышает 200 строк.

```
корень проекта/
│
├── .qwen/                              ← конфигурация агента
│   ├── settings.json                   ← MCP серверы + навыки
│   ├── QWEN.md                         ← системный промпт
│   └── skills/
│       └── TRANSCRIPTION_SKILL.md      ← навык транскрипции (главный файл)
│
├── tools/
│   ├── extract_audio.py                ← CLI: видео → WAV       [~120 строк]
│   └── transcribe.py                   ← CLI: WAV → JSON        [~180 строк]
│
├── engines/                            ← движки транскрипции
│   ├── __init__.py                     ← EngineFactory           [~50 строк]
│   ├── base_engine.py                  ← BaseEngine ABC          [~60 строк]
│   ├── faster_whisper.py               ← faster-whisper (локально) [~120 строк]
│   ├── openai_whisper.py               ← OpenAI Whisper API     [~90 строк]
│   ├── groq_whisper.py                 ← Groq API               [~90 строк]
│   └── whisperx_engine.py              ← WhisperX + диаризация  [~130 строк]
│
├── tests/
│   ├── conftest.py
│   ├── test_engines.py
│   └── test_tools.py
│
├── output/                             ← создаётся при запуске
│   └── {job_id}/
│       ├── audio.wav
│       ├── transcript_raw.json
│       ├── transcript_clean.txt
│       ├── transcript_clean.srt
│       └── report.md
│
├── temp/                               ← временные файлы
├── utils.py                            ← общие утилиты           [~80 строк]
├── config.yaml                         ← конфиг движка
├── requirements.txt
├── PROJECT_SPEC.md                     ← этот файл
├── DEVELOPMENT_STEPS.md                ← пошаговый план
└── README.md
```

---

## 3. Сменный движок транскрипции — главная точка гибкости

### Сравнение движков

| Движок | Ключ в config | Локальный? | Скорость | Качество | Цена |
|---|---|---|---|---|---|
| faster-whisper | `faster_whisper` | ✅ | ★★★★ | ★★★★ | Бесплатно |
| WhisperX | `whisperx` | ✅ | ★★★ | ★★★★★ | Бесплатно |
| OpenAI Whisper API | `openai` | ❌ | ★★★★★ | ★★★★★ | $0.006/мин |
| Groq Whisper API | `groq` | ❌ | ★★★★★ | ★★★★ | Бесплатно (лимиты) |
| AssemblyAI | `assemblyai` | ❌ | ★★★★ | ★★★★★ | $0.01/мин |

### Как поменять движок

**Способ 1 — в `config.yaml` (постоянно):**
```yaml
transcription:
  engine: groq   # ← просто поменять эту строку
```

**Способ 2 — флагом CLI (для одного запуска):**
```bash
python tools/transcribe.py audio.wav --engine openai
python tools/transcribe.py audio.wav --engine faster_whisper --model-size small
```

**Способ 3 — Qwen меняет движок сам** (если пользователь просит переделать):
```
"перетранскрибируй с движком groq"
→ Qwen вызывает: python tools/transcribe.py audio.wav --engine groq
→ Qwen перечитывает новый transcript_raw.json
→ Qwen перезаписывает report.md
```

### Паттерн Strategy + Factory

```python
# engines/base_engine.py
class BaseEngine(ABC):
    @abstractmethod
    def transcribe(self, audio_path: str, language: str | None) -> list[dict]:
        """
        Возвращает список сегментов:
        [{"start": 0.0, "end": 3.5, "text": "...", "confidence": 0.95}, ...]
        """

# engines/__init__.py — фабрика
def create_engine(engine_name: str, config: dict) -> BaseEngine:
    engines = {
        "faster_whisper": FasterWhisperEngine,
        "whisperx":       WhisperXEngine,
        "openai":         OpenAIWhisperEngine,
        "groq":           GroqWhisperEngine,
    }
    if engine_name not in engines:
        raise ValueError(f"Unknown engine: {engine_name}. Available: {list(engines.keys())}")
    return engines[engine_name](config)
```

Добавить новый движок = создать один файл `engines/my_engine.py`, реализовать `transcribe()`, добавить в словарь фабрики.

---

## 4. Инструмент 1: `tools/extract_audio.py`

### Интерфейс CLI
```bash
python tools/extract_audio.py <video_path> [OPTIONS]

OPTIONS:
  --output PATH      Куда сохранить WAV (по умолчанию: output/{job_id}/audio.wav)
  --normalize        Включить loudnorm EBU R128
  --denoise          Включить шумоподавление anlmdn
  --job-id TEXT      Использовать указанный ID (иначе генерируется UUID8)
  --config PATH      Путь к config.yaml (по умолчанию: ./config.yaml)
```

### Что делает
1. `ffprobe` — проверить файл и наличие аудиодорожки
2. Создать директорию `output/{job_id}/`
3. `ffmpeg` — извлечь WAV: `-ar 16000 -ac 1 -sample_fmt s16`
4. Опционально: фильтры нормализации и шумоподавления
5. Вывести в `stdout` результирующий JSON

### Вывод (stdout)
```json
{
  "job_id": "a1b2c3d4",
  "audio_path": "output/a1b2c3d4/audio.wav",
  "duration_seconds": 3610.5,
  "duration_formatted": "1:00:10",
  "video_format": "mp4"
}
```

### Коды ошибок
| Код | Причина |
|---|---|
| 1 | Файл не найден |
| 2 | Нет аудиодорожки |
| 3 | Ошибка FFmpeg |

---

## 5. Инструмент 2: `tools/transcribe.py`

### Интерфейс CLI
```bash
python tools/transcribe.py <audio_path> [OPTIONS]

OPTIONS:
  --engine TEXT        faster_whisper | whisperx | openai | groq | assemblyai
  --model-size TEXT    tiny | base | small | medium | large-v3
  --language TEXT      ru | en | ... (пусто = автоопределение)
  --output PATH        Куда сохранить JSON
  --config PATH        Путь к config.yaml
```

### Что делает
1. Загрузить `config.yaml`, применить флаги CLI
2. `create_engine(engine_name, config)` — создать движок
3. `engine.transcribe(audio_path, language)` — получить сегменты
4. Обогатить: добавить `start_formatted`, `end_formatted`, `id`
5. Сохранить `transcript_raw.json`
6. Вывести сводку в `stderr`, путь к файлу в `stdout`

---

## 6. Формат `transcript_raw.json`

```json
{
  "meta": {
    "engine": "faster_whisper",
    "model": "large-v3",
    "language": "ru",
    "language_probability": 0.98,
    "total_duration_seconds": 3610.5,
    "total_duration_formatted": "1:00:10",
    "audio_path": "output/a1b2c3d4/audio.wav",
    "created_at": "2025-03-19T14:23:00"
  },
  "segments": [
    {
      "id": 0,
      "start": 0.0,
      "end": 3.52,
      "start_formatted": "00:00:00",
      "end_formatted": "00:00:03",
      "text": "добро пожаловать на лекцию по питону",
      "confidence": 0.94,
      "speaker": null
    }
  ]
}
```

---

## 7. Конфигурация (`config.yaml`)

```yaml
# Движок транскрипции
# Доступные: faster_whisper | whisperx | openai | groq | assemblyai
transcription:
  engine: faster_whisper
  model_size: large-v3        # tiny | base | small | medium | large-v3
  device: auto                # auto | cpu | cuda
  beam_size: 5
  chunk_size_minutes: 10
  language: ""                # "" = автоопределение; "ru", "en", ...
  cloud_model: whisper-1      # для openai; для groq: whisper-large-v3-turbo

# API ключи (лучше через переменные окружения)
api_keys:
  openai: ""       # или OPENAI_API_KEY
  groq: ""         # или GROQ_API_KEY
  assemblyai: ""   # или ASSEMBLYAI_API_KEY

# Аудио
audio:
  normalize: false
  noise_reduction: false

# Пути
paths:
  output_dir: ./output
  temp_dir: ./temp
```

---

## 8. Стек технологий

| Компонент | Технология |
|---|---|
| Язык | Python 3.11+ |
| CLI | `argparse` (встроен) |
| Конфиг | `PyYAML` |
| Аудио | `ffmpeg-python` + FFmpeg |
| Локальная транскрипция | `faster-whisper` |
| Диаризация (опц.) | `whisperx` |
| Облачная транскрипция | `openai` / `groq` SDK |
| Паттерн движков | Strategy + Factory |

### `requirements.txt`
```
# Обязательные
ffmpeg-python>=0.2.0
PyYAML>=6.0

# Выбрать локальный движок:
faster-whisper>=1.0.3
# whisperx>=3.1.5

# Выбрать облачные SDK при необходимости:
# openai>=1.30.0
# groq>=0.9.0
# assemblyai>=0.26.0

# Разработка
pytest>=8.2.0
ruff>=0.4.0
```

---

## 9. MCP серверы (`.qwen/settings.json`)

| Сервер | Зачем |
|---|---|
| `filesystem` | Чтение/запись всех файлов проекта |
| `sequential-thinking` | Алгоритм chunking и логика фабрики движков |
| `memory` | Запомнить выбранный движок между сессиями |

---

## 10. Предложенные улучшения

### Заложены в архитектуру
- **Сменный движок** — новый движок = один файл в `engines/`
- **Кеш транскрипции** — если `transcript_raw.json` уже есть, пропустить шаг 2
- **Флагирование** — Qwen помечает сегменты с `confidence < 0.7` меткой `[?]`

### Рекомендуется добавить
1. **WhisperX** — бесплатная диаризация спикеров (`[SPEAKER_00]`, `[SPEAKER_01]`)
2. **Поддержка URL** — добавить `yt-dlp` вызов в `extract_audio.py` перед FFmpeg
3. **Пакетный режим** — `python tools/transcribe.py --batch ./videos/*.mp4`
4. **Оценка стоимости** — перед облачным движком: `~60 мин × $0.006 = ~$0.36`
