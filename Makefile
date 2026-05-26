.PHONY: up down migrate seed run setup

up:
	docker compose up -d
	@echo "Waiting for Postgres to be ready..."
	@until docker compose exec postgres pg_isready -U postgres -q; do sleep 1; done
	@echo "Postgres is ready."

down:
	docker compose down

migrate:
	python manage.py makemigrations && python manage.py migrate

seed:
	python manage.py seed_db

run:
	python manage.py runserver

# First-time setup: start Docker services, migrate, seed, then run
setup: up migrate seed run
