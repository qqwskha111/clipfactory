# ClipFactory
FastAPI + Celery + Redis + Postgres. Клипы из видео и мультики по промту.

## Запуск
docker compose up --build -d   # Ollama на хосте: ollama serve
Локально (Windows): uvicorn backend.app.main:app --port 8000
и celery -A backend.app.celery_app worker -P solo -l info

## Мультик по промту
Формат «История по промту» (story): одна сцена на каждое действие промта,
события strike / open_eyes / stand / wear анимируются рендерером.
TTS-кэш ключуется хэшем текста+голоса (storage/tts_cache).
