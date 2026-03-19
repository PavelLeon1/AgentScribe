# 🎬 AgentScribe

> Локальный ИИ-агент для транскрипции видео. Загружаешь видео — получаешь текст, субтитры и структурированный отчёт.

Построен на [faster-whisper](https://github.com/SYSTRAN/faster-whisper) + Qwen Code. Никаких облачных сервисов по умолчанию — всё работает локально на твоём GPU.

---

## Что делает

1. Извлекает аудиодорожку из видео (FFmpeg)
2. Транскрибирует речь в текст с точными таймкодами (Whisper)
3. Qwen-агент редактирует текст и пишет отчёт своим интеллектом

**На выходе три файла:**

| Файл | Что внутри |
|---|---|
| `transcript_clean.txt` | Чистый текст с таймкодами `[HH:MM:SS]` |
| `transcript_clean.srt` | Субтитры — можно сразу загрузить на YouTube |
| `report.md` | Резюме + ключевые тезисы + оглавление по времени |

---

## Требования

- Python 3.11+
- FFmpeg
- NVIDIA GPU (рекомендуется) или CPU
- [Qwen Code](https://github.com/QwenLM/qwen-code) — для запуска агента

---

## Установка

### 1. Клонировать репозиторий

```bash
git clone https://github.com/your-username/AgentScribe.git
cd AgentScribe
```

### 2. Установить FFmpeg

**Windows:**
```
1. Скачать: https://www.gyan.dev/ffmpeg/builds/
   → ffmpeg-release-essentials.zip
2. Распаковать в C:\ffmpeg\
3. Добавить C:\ffmpeg\bin в системный PATH
4. Перезапустить терминал
5. Проверить: ffmpeg -version
```

**macOS:**
```bash
brew install ffmpeg
```

**Ubuntu/Debian:**
```bash
sudo apt install ffmpeg
```

### 3. Создать виртуальное окружение

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 4. Установить зависимости Python

```bash
pip install -r requirements.txt
```

### 5. Установить Qwen Code

```bash
npm install -g @qwen-ai/qwen-code
```

---

## Настройка GPU (Windows + NVIDIA)

Если у тебя NVIDIA видеокарта — транскрипция будет в разы быстрее. Без настройки работает на CPU, но медленно.

### Шаг 1 — Проверить что GPU видна

```bash
nvidia-smi
```

Должна отобразиться карточка с названием GPU. Если нет — установить драйверы с [nvidia.com](https://www.nvidia.com/drivers).

### Шаг 2 — Установить CUDA Toolkit 12.6

Скачать: **https://developer.nvidia.com/cuda-12-6-0-download-archive**

```
Windows → x86_64 → 11 → exe (local)
```

Установить через **Express** (автоматически добавит в PATH).

### Шаг 3 — Проверить что CUDA доступна Python

```bash
python -c "import ctranslate2; print(ctranslate2.get_supported_compute_types('cuda'))"
```

Ожидаемый вывод:
```
{'float16', 'int8_float16', 'int8', 'float32', ...}
```

### Шаг 4 — Включить режим разработчика (убирает предупреждение про symlinks)

`Пуск` → **Параметры** → **Система** → **Для разработчиков** → включить **Режим разработчика** → перезапустить терминал.

---

## Конфигурация

Все настройки в файле `config.yaml`:

```yaml
transcription:
  engine: faster_whisper   # движок по умолчанию
  model_size: large-v3     # качество транскрипции
  device: cuda             # cuda (GPU) или cpu
  language: ""             # "" = автоопределение, или "ru", "en" и т.д.
```

### Выбор размера модели

| Модель | VRAM / RAM | Скорость на CPU | Качество |
|---|---|---|---|
| `tiny` | 0.5 GB | ~2 сек / мин | Базовое |
| `base` | 0.7 GB | ~5 сек / мин | Нормальное |
| `small` | 1.2 GB | ~15 сек / мин | Хорошее |
| `medium` | 2.5 GB | ~60 сек / мин | Очень хорошее |
| `large-v3` | 5.0 GB | ~5 мин / мин | **Лучшее** |

> При первом запуске модель скачивается автоматически (~1–3 GB в зависимости от размера)  
> и сохраняется в `C:\Users\<имя>\.cache\huggingface\hub\`

---

## Использование

### Вариант 1 — Через Qwen-агента (рекомендуется)

Запустить Qwen Code в папке проекта:

```bash
qwen
```

Написать в чат:

```
транскрибируй D:\Videos\my_lecture.mp4
```

Агент автоматически загрузит навык транскрипции и пройдёт все шаги сам.

### Вариант 2 — Напрямую из командной строки

```bash
# Шаг 1: извлечь аудио
python tools/extract_audio.py "D:\Videos\my_lecture.mp4"

# Вывод покажет job_id, например: a1b2c3d4
# Шаг 2: транскрибировать
python tools/transcribe.py "output\a1b2c3d4\audio.wav"
```

### Полезные флаги

```bash
# Указать язык явно (ускоряет старт)
python tools/transcribe.py audio.wav --language ru

# Выбрать движок на лету
python tools/transcribe.py audio.wav --engine groq

# Выбрать размер модели
python tools/transcribe.py audio.wav --model-size small

# Нормализовать тихое аудио
python tools/extract_audio.py video.mp4 --normalize

# Подавить шум (для шумных записей)
python tools/extract_audio.py video.mp4 --denoise
```

---

## Поддерживаемые движки транскрипции

| Движок | Ключ | Локально? | Скорость | Качество | Цена |
|---|---|---|---|---|---|
| faster-whisper | `faster_whisper` | ✅ | ★★★★ | ★★★★ | Бесплатно |
| WhisperX | `whisperx` | ✅ | ★★★ | ★★★★★ | Бесплатно |
| OpenAI Whisper | `openai` | ❌ | ★★★★★ | ★★★★★ | $0.006/мин |
| Groq | `groq` | ❌ | ★★★★★ | ★★★★ | Бесплатно (7200 сек/сутки) |

### Настройка облачных движков

**Groq** (бесплатно, быстро):
```bash
# Получить ключ: https://console.groq.com
# Windows
setx GROQ_API_KEY "gsk_ваш_ключ"

# macOS / Linux
export GROQ_API_KEY="gsk_ваш_ключ"
```

**OpenAI**:
```bash
# Windows
setx OPENAI_API_KEY "sk-ваш_ключ"

# macOS / Linux
export OPENAI_API_KEY="sk-ваш_ключ"
```

Затем поменять движок в `config.yaml` или передать флагом:
```bash
python tools/transcribe.py audio.wav --engine groq
```

### Добавить свой движок

```
1. Создать engines/my_engine.py
2. Унаследоваться от BaseEngine
3. Реализовать метод transcribe() → list[dict]
4. Добавить ключ в create_engine() в engines/__init__.py
```

---

## Структура проекта

```
AgentScribe/
├── .qwen/
│   ├── settings.json              # MCP серверы
│   ├── QWEN.md                    # системный промпт агента
│   └── skills/
│       └── transcription/
│           └── SKILL.md           # навык транскрипции
│
├── engines/                       # движки транскрипции
│   ├── base_engine.py             # абстрактный базовый класс
│   ├── faster_whisper.py          # локальный (по умолчанию)
│   ├── openai_whisper.py          # OpenAI API
│   └── groq_whisper.py            # Groq API
│
├── tools/
│   ├── extract_audio.py           # видео → WAV
│   └── transcribe.py              # WAV → JSON (сменный движок)
│
├── output/                        # результаты (создаётся автоматически)
│   └── {job_id}/
│       ├── audio.wav
│       ├── transcript_raw.json
│       ├── transcript_clean.txt
│       ├── transcript_clean.srt
│       └── report.md
│
├── utils.py                       # общие утилиты
├── config.yaml                    # настройки
└── requirements.txt
```

---

## Тесты

```bash
pytest tests/ -v
```

---

## Решение проблем

**`cublas64_12.dll is not found`**  
→ Установить [CUDA Toolkit 12.6](https://developer.nvidia.com/cuda-12-6-0-download-archive), перезапустить терминал.

**Модель грузится очень долго / таймаут**  
→ Уменьшить `model_size: small` в `config.yaml` или использовать `--engine groq`.

**Предупреждение про symlinks на Windows**  
→ Включить Режим разработчика в Параметрах Windows или запустить терминал от имени администратора.

**`No module named 'faster_whisper'`**  
→ Убедиться что venv активирован: `venv\Scripts\activate`

**Язык определился неверно**  
→ Указать явно: `python tools/transcribe.py audio.wav --language ru`

---

## Лицензия

MIT
