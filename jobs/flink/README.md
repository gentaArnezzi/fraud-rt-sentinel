# Fraud Detection Flink Job

This directory contains the fraud detection streaming job that processes transaction events from Kafka.

## Structure

- `fraud_detection_job.py` - Main streaming job
- `src/` - Source modules
  - `transaction.py` - Transaction model
  - `rules_engine.py` - Rules evaluation engine
  - `redis_enrichment.py` - Redis feature enrichment
  - `database_sinks.py` - PostgreSQL and TimescaleDB sinks
  - `kafka_consumer.py` - Kafka consumer
  - `kafka_producer.py` - Kafka producer (for testing)
- `rules/` - Rule YAML files
- `load_rules.py` - Script to load rules into database

## Usage

### Load Rules

```bash
# Load rules from YAML files
python load_rules.py rules/ --activate

# Or using Docker
docker compose exec flink-job python load_rules.py /app/rules/ --activate
```

### Run Job

```bash
# Using Docker Compose (recommended)
docker compose up flink-job

# Or directly
python fraud_detection_job.py
```

### Generate Test Transactions

```bash
# Generate 100 transactions at 10 TPS
python tools/generate_transactions.py --count 100 --rate 10

# Generate with fraud ratio
python tools/generate_transactions.py --count 1000 --rate 50 --fraud-ratio 0.2
```

## Environment Variables

- `KAFKA_BOOTSTRAP_SERVERS` - Kafka bootstrap servers (default: localhost:9092)
- `KAFKA_TOPIC` - Kafka topic (default: transactions.v1)
- `REDIS_URL` - Redis connection URL (default: redis://localhost:6379/0)
- `DATABASE_URL` - PostgreSQL connection URL

## Rules Engine

Rules are defined in YAML format and stored in the database. The job loads rules on startup and reloads them every 60 seconds (hot-reload).

### Rule Format

```yaml
id: R_HIGH_AMOUNT_CRYPTO
name: High Amount on Crypto Merchants
version: 3
enabled: true
when:
  all:
    - field: amount
      op: ">"
      value: 50000000
    - field: is_crypto_merchant
      op: "=="
      value: true
then:
  severity: critical
  score: 0.95
  actions:
    - type: emit_alert
```

## Features

- **Rule Evaluation**: Evaluates rules against transactions
- **Redis Enrichment**: Enriches transactions with features from Redis
- **Alert Generation**: Generates alerts when rules match
- **Metrics Collection**: Collects latency and throughput metrics
- **Hot Reload**: Reloads rules without restarting the job

## Performance

- Target p99 latency: < 200ms
- Throughput: ≥ 2k EPS
- Rules are evaluated in-memory for low latency
- Redis features are cached and updated per transaction



