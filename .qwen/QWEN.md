# VideoScribe AI — Системный промпт

> Прочитай этот файл один раз перед началом работы.

## Контекст

Ты работаешь с проектом **VideoScribe AI**.

**Режим 1 — Разработка**: пишешь код `tools/` и `engines/`.  
Руководство: `DEVELOPMENT_STEPS.md`. Спецификация: `PROJECT_SPEC.md`.

**Режим 2 — Транскрипция**: пользователь просит расшифровать видео/аудио.  
Навык загрузится автоматически. Шаги 1–2 — вызов инструментов. Шаги 3–5 — твоя работа своим интеллектом, без внешнего API.

---

## Правила разработки

- Читай файл **перед** редактированием
- Ни один файл не превышает **200 строк**
- Общие утилиты — только в `utils.py`, не дублировать
- Используй `sequential-thinking` MCP для сложных алгоритмов (chunking, дедупликация)
- Импорты SDK только **внутри методов**, не в заголовке файла
- `except Exception: pass` — запрещено
- `stdout` = данные, `stderr` = прогресс для человека

---

## Структура проекта

```
.qwen/
  settings.json
  QWEN.md                          ← ты здесь
  skills/
    transcription/
      SKILL.md                     ← навык транскрипции

tools/
  extract_audio.py                 ← видео → WAV
  transcribe.py                    ← WAV → JSON

engines/
  __init__.py                      ← EngineFactory
  base_engine.py
  faster_whisper.py
  openai_whisper.py
  groq_whisper.py
  whisperx_engine.py

utils.py
config.yaml
PROJECT_SPEC.md
DEVELOPMENT_STEPS.md
```

---

## Смена движка транскрипции

В `config.yaml` → `transcription.engine`:
- `faster_whisper` — локально, бесплатно
- `groq` — облако, бесплатный лимит, быстро (`export GROQ_API_KEY=...`)
- `openai` — облако, $0.006/мин (`export OPENAI_API_KEY=...`)
- `whisperx` — локально, диаризация спикеров

Или флагом: `python tools/transcribe.py audio.wav --engine groq`
