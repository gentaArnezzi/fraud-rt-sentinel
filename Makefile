.PHONY: help up down logs ps restart clean build test

help: ## Show this help message
	@echo 'Usage: make [target]'
	@echo ''
	@echo 'Available targets:'
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "  %-15s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

up: ## Start all services (with build)
	docker compose up -d

up-dev: ## Start all services in dev mode (no build, uses Docker Hub images)
	docker compose -f docker-compose.dev.yml up -d

up-light: ## Start only infrastructure services (no apps, run locally)
	docker compose -f docker-compose.light.yml up -d

down: ## Stop all services
	docker compose down

down-dev: ## Stop dev services
	docker compose -f docker-compose.dev.yml down

down-light: ## Stop light services
	docker compose -f docker-compose.light.yml down

logs: ## View logs (usage: make logs SERVICE=api)
	docker compose logs -f $(SERVICE)

logs-dev: ## View logs in dev mode (usage: make logs-dev SERVICE=api)
	docker compose -f docker-compose.dev.yml logs -f $(SERVICE)

ps: ## Show service status
	docker compose ps

ps-dev: ## Show service status (dev mode)
	docker compose -f docker-compose.dev.yml ps

restart: ## Restart all services
	docker compose restart

clean: ## Stop and remove all containers, volumes, and networks
	docker compose down -v --remove-orphans

build: ## Build all services
	docker compose build

test: ## Run system tests
	./scripts/test_system.sh

setup: ## Run setup script
	./scripts/setup.sh

setup-simple: ## Run simple setup script (just starts services)
	./scripts/simple_setup.sh

setup-dev: ## Run development setup script (no build, uses Docker Hub)
	./scripts/setup_dev.sh

install-flink-deps: ## Install Flink job dependencies (dev mode)
	./scripts/install_flink_deps.sh

quick-fix-yaml: ## Quick fix: Install minimal dependencies for load_rules.py
	./scripts/quick_fix_yaml.sh

fix-docker: ## Fix common Docker issues
	./scripts/fix_docker.sh

fix-docker-corruption: ## Fix Docker filesystem corruption (readlink error)
	@echo "⚠️  WARNING: This will reset Docker and delete all containers/images/volumes"
	@echo "For safer option, use Docker Desktop: Settings → Troubleshoot → Reset to factory defaults"
	@read -p "Continue? (y/N): " -n 1 -r; echo; \
	if [[ $$REPLY =~ ^[Yy]$$ ]]; then \
		docker system prune -a --volumes -f; \
		echo "✅ Docker reset complete. Please restart Docker Desktop and try: docker compose up -d"; \
	else \
		echo "Cancelled."; \
	fi

load-rules: ## Load rules into database (production mode)
	docker compose exec flink-job python load_rules.py /app/rules/ --activate

load-rules-dev: ## Load rules into database (development mode)
	@echo "⏳ Ensuring minimal dependencies are installed for load_rules.py..."
	@docker compose -f docker-compose.dev.yml exec -T flink-job sh -c " \
		if [ ! -f /root/.installed/.minimal_deps_installed ]; then \
			echo 'Installing minimal Python dependencies (pyyaml, psycopg2-binary)...' && \
			pip install --no-cache-dir pyyaml==6.0.1 psycopg2-binary==2.9.9 && \
			mkdir -p /root/.installed && \
			touch /root/.installed/.minimal_deps_installed; \
		fi \
	" || echo "⚠️  Container might not be ready, waiting..."
	@sleep 2
	@echo "📦 Loading rules into database..."
	docker compose -f docker-compose.dev.yml exec flink-job python load_rules.py /app/rules/ --activate

generate-tx: ## Generate test transactions (usage: make generate-tx COUNT=100 RATE=10)
	python tools/generate_transactions.py --count $(or $(COUNT),100) --rate $(or $(RATE),10) --fraud-ratio 0.2

generate-tx-dev: ## Generate test transactions in dev mode (usage: make generate-tx-dev COUNT=100 RATE=10)
	@echo "📤 Generating test transactions..."
	@echo "⏳ Ensuring all services are running..."
	@docker compose -f docker-compose.dev.yml up -d kafka zookeeper 2>/dev/null || true
	@echo "⏳ Waiting for containers to be ready..."
	@sleep 8
	@echo "📦 Copying script to container..."
	@docker compose -f docker-compose.dev.yml cp tools/generate_transactions.py flink-job:/tmp/generate_transactions.py
	@docker compose -f docker-compose.dev.yml exec flink-job sh -c 'python -c "import confluent_kafka" 2>/dev/null || (echo "Installing confluent-kafka..." && pip install --no-cache-dir confluent-kafka==2.3.0)' || echo "⚠️  Warning: Could not install confluent-kafka, continuing anyway..."
	@echo "🚀 Generating transactions..."
	@docker compose -f docker-compose.dev.yml exec flink-job python /tmp/generate_transactions.py --count $(or $(COUNT),100) --rate $(or $(RATE),10) --fraud-ratio $(or $(FRAUD_RATIO),0.2) --kafka-bootstrap kafka:29092 || echo "⚠️  Script completed with warnings (check output above)"

drift-monitor: ## Run drift monitoring job to calculate PSI/KS metrics
	@echo "📊 Running drift monitoring job..."
	@docker compose -f docker-compose.dev.yml exec flink-job python drift_monitoring_job.py

db-migrate: ## Run database migrations
	docker compose exec postgres psql -U fraud_user -d fraud_db -f /docker-entrypoint-initdb.d/001_init_schema.sql

db-shell: ## Open PostgreSQL shell
	docker compose exec postgres psql -U fraud_user -d fraud_db

redis-cli: ## Open Redis CLI
	docker compose exec redis redis-cli

kafka-topics: ## List Kafka topics
	docker compose exec kafka kafka-topics --bootstrap-server localhost:9092 --list

api-logs: ## View API logs
	docker compose logs -f api

web-logs: ## View web logs
	docker compose logs -f web

install-api: ## Install API dependencies
	cd app-api && pip install -r requirements.txt

install-web: ## Install web dependencies
	cd app-web && npm install

dev-api: ## Run API in development mode (requires venv)
	cd app-api && uvicorn main:app --reload --port 8000

dev-web: ## Run web in development mode
	cd app-web && npm run dev


