#!/bin/bash

# Setup script for Fraud Detection System
# Don't exit on error - we want to continue even if some steps fail
set +e

echo "🚀 Setting up Fraud Detection System..."

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker and try again."
    exit 1
fi

# Check if Docker Compose is available
if ! command -v docker compose &> /dev/null; then
    echo "❌ Docker Compose is not installed. Please install Docker Compose and try again."
    exit 1
fi

echo "✅ Docker is running"

# Start services
echo "📦 Starting services..."
docker compose up -d

# Wait for services to be healthy
echo "⏳ Waiting for services to be ready (this may take a minute)..."
sleep 15

# Check service health (don't use JSON format to avoid parsing issues)
echo "🔍 Checking service health..."
docker compose ps 2>&1 | head -20 || true

# Wait for database to be ready
echo "📝 Waiting for database to be ready..."
for i in {1..30}; do
    if docker compose exec -T postgres psql -U fraud_user -d fraud_db -c "SELECT 1;" > /dev/null 2>&1; then
        echo "✅ Database is ready"
        break
    fi
    if [ $i -eq 30 ]; then
        echo "⚠️  Database might not be ready. Continuing anyway..."
    else
        sleep 2
    fi
done

# Load rules
if [ -d "jobs/flink/rules" ]; then
    echo "📋 Loading rules from YAML files..."
    # Wait a bit for flink-job container to be ready
    sleep 10
    if docker compose exec flink-job python load_rules.py /app/rules/ --activate 2>&1; then
        echo "✅ Rules loaded successfully"
    else
        echo "⚠️  Could not load rules. The flink-job container might not be ready yet."
        echo "   You can load them manually later with:"
        echo "   docker compose exec flink-job python load_rules.py /app/rules/ --activate"
    fi
else
    echo "⚠️  Rules directory not found. Skipping rule loading."
fi

# Create Kafka topic if it doesn't exist (wait for Kafka to be ready)
echo "📨 Waiting for Kafka to be ready..."
sleep 15
echo "📨 Creating Kafka topic..."
if docker compose exec kafka kafka-topics --create \
    --bootstrap-server localhost:9092 \
    --topic transactions.v1 \
    --partitions 1 \
    --replication-factor 1 \
    --if-not-exists 2>&1; then
    echo "✅ Kafka topic created or already exists"
else
    echo "⚠️  Could not create Kafka topic. It might already exist or Kafka is not ready yet."
    echo "   You can create it manually later with:"
    echo "   docker compose exec kafka kafka-topics --create --bootstrap-server localhost:9092 --topic transactions.v1 --partitions 1 --replication-factor 1"
fi

echo ""
echo "✅ Setup complete!"
echo ""
echo "📊 Access the services:"
echo "   - Web Dashboard: http://localhost:3000"
echo "   - API Docs: http://localhost:8000/docs"
echo "   - API Health: http://localhost:8000/health"
echo ""
echo "🧪 Generate test transactions:"
echo "   python tools/generate_transactions.py --count 100 --rate 10"
echo ""
echo "📝 View logs:"
echo "   docker compose logs -f flink-job"
echo "   docker compose logs -f api"
echo ""

