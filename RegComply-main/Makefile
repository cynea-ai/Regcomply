.PHONY: dev db migrate seed test-api test-web clean

dev:
	docker compose -f docker/docker-compose.yml up --build

db:
	docker compose -f docker/docker-compose.yml up db

migrate:
	cd apps/api && alembic upgrade head

seed:
	cd apps/api && python -m app.pipeline.seed

test-api:
	cd apps/api && pytest

test-web:
	cd apps/web && pnpm test

clean:
	docker compose -f docker/docker-compose.yml down -v
