#!/bin/bash

# Development setup script - No build required, uses Docker Hub images

set +e  # Don't exit on error

echo "🚀 Starting Fraud Detection System (Development Mode)"
echo "   Using Docker Hub images - No build required!"
echo ""

cd "$(dirname "$0")/.."

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker Desktop first."
    exit 1
fi

# Start services using development compose file
echo "📦 Starting services (development mode)..."
docker compose -f docker-compose.dev.yml up -d

if [ $? -ne 0 ]; then
    echo "❌ Failed to start services"
    echo "💡 Try: docker compose -f docker-compose.dev.yml up -d"
    exit 1
fi

echo ""
echo "⏳ Waiting for services to be ready..."
sleep 30

# Check service status
echo ""
echo "📊 Service status:"
docker compose -f docker-compose.dev.yml ps | head -20 || true

echo ""
echo "✅ Services started!"
echo ""
echo "📋 Next steps:"
echo "   1. Wait for services to be fully ready (30-60 seconds)"
echo "   2. Load rules:"
echo "      docker compose -f docker-compose.dev.yml exec flink-job python load_rules.py /app/rules/ --activate"
echo "   3. Create Kafka topic:"
echo "      docker compose -f docker-compose.dev.yml exec kafka kafka-topics --create \\"
echo "        --bootstrap-server localhost:9092 \\"
echo "        --topic transactions.v1 \\"
echo "        --partitions 1 \\"
echo "        --replication-factor 1"
echo "   4. Generate test data:"
echo "      python tools/generate_transactions.py --count 100 --rate 10"
echo "   5. View dashboard:"
echo "      open http://localhost:3000"
echo ""
echo "💡 Tip: Use 'make up-dev' for quick start next time!"
echo ""


