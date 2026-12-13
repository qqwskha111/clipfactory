up:
	docker compose up --build

up-ai:
	docker compose --profile ai up --build

down:
	docker compose down

logs:
	docker compose logs -f

pull-model:
	docker compose exec ollama ollama pull llama3.1

dev-api:
	uvicorn backend.app.main:app --reload

dev-worker:
	celery -A backend.app.celery_app worker --loglevel=info --concurrency=1