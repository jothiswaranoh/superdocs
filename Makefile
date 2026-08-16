COMPOSE=docker compose

.PHONY: help build up down restart start stop logs ps clean rebuild

help:
	@echo "SuperDocs AI Assistant"
	@echo ""
	@echo "Available commands:"
	@echo "  make build      Build all Docker images"
	@echo "  make up         Start all containers"
	@echo "  make start      Start all containers in background"
	@echo "  make down       Stop and remove all containers"
	@echo "  make stop       Stop all containers"
	@echo "  make restart    Restart all containers"
	@echo "  make logs       Show logs from all containers"
	@echo "  make backend-logs   Show backend logs"
	@echo "  make frontend-logs  Show frontend logs"
	@echo "  make db-logs       Show PostgreSQL logs"
	@echo "  make ps         Show container status"
	@echo "  make rebuild    Rebuild images and start containers"
	@echo "  make clean      Stop containers and remove volumes"

build:
	$(COMPOSE) build

up:
	$(COMPOSE) up

start:
	$(COMPOSE) up -d

down:
	$(COMPOSE) down

stop:
	$(COMPOSE) stop

restart:
	$(COMPOSE) restart

logs:
	$(COMPOSE) logs -f

backend-logs:
	$(COMPOSE) logs -f backend

frontend-logs:
	$(COMPOSE) logs -f frontend

db-logs:
	$(COMPOSE) logs -f postgres

ps:
	$(COMPOSE) ps

backend-shell:
	docker exec -it superdocs-backend /bin/bash

frontend-shell:
	docker exec -it superdocs-frontend /bin/sh

db-shell:
	docker exec -it superdocs-postgres psql -U superdocs_user -d superdocs

rebuild:
	$(COMPOSE) down
	$(COMPOSE) build --no-cache
	$(COMPOSE) up -d

clean:
	$(COMPOSE) down -v