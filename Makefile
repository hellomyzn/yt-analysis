up:
	docker-compose up -d --build
build:
	docker-compose build --no-cache --force-rm
stop:
	docker-compose stop
down:
	docker-compose down
restart:
	@make down
	@make up
destroy:
	docker-compose down --rmi all --volumes
destroy-volumes:
	docker-compose down --volumes
ps:
	docker-compose ps
logs:
	docker-compose logs
python:
	docker-compose exec python3 bash
start:
	@make up
run:
	@make up
	@echo "Waiting for container to be ready..."
	@sleep 2
	docker-compose exec python3 bash -c "python main.py"
	@make down
lint:
	docker-compose exec -T python3 python -m ruff check .
format:
	docker-compose exec -T python3 python -m ruff format .
format-check:
	docker-compose exec -T python3 python -m ruff format --check .
test:
	docker-compose exec -T python3 python -m pytest --cov --cov-report=term-missing \
		--ignore=tests/integration \
		--cov-fail-under=$$(grep -m1 fail_under pyproject.toml | grep -oE '[0-9]+')
test-integration:
	docker-compose exec -T python3 python -m pytest tests/integration -v
check:
	@make lint
	@make format-check
	@make test

