.PHONY: up down restart logs ps migrate rebuild

ENV_FILE := .env.docker
COMPOSE := docker compose --env-file $(ENV_FILE)

up:
	$(COMPOSE) up --build

down:
	$(COMPOSE) down

restart:
	$(COMPOSE) down
	$(COMPOSE) up --build

ps:
	$(COMPOSE) ps

logs:
	$(COMPOSE) logs -f

migrate:
	$(COMPOSE) run --rm migrate

rebuild:
	$(COMPOSE) build --no-cache

