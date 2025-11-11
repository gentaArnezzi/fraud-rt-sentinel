#!/bin/bash

# Simple setup script - just starts the services
# More robust version that doesn't fail on errors

echo "🚀 Starting Fraud Detection System..."

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker and try again."
    exit 1
fi

echo "✅ Docker is running"

# Start services
echo "📦 Starting all services..."
docker compose up -d

echo ""
echo "⏳ Services are starting. Please wait 30-60 seconds for them to be ready."
echo ""
echo "📊 Once ready, access:"
echo "   - Web Dashboard: http://localhost:3000"
echo "   - API Docs: http://localhost:8000/docs"
echo "   - API Health: http://localhost:8000/health"
echo ""
echo "📋 Next steps:"
echo "   1. Wait for services to be healthy (check with: docker compose ps)"
echo "   2. Load rules: docker compose exec flink-job python load_rules.py /app/rules/ --activate"
echo "   3. Generate test data: python tools/generate_transactions.py --count 100 --rate 10"
echo ""
echo "📝 Check service status:"
echo "   docker compose ps"
echo ""
echo "📝 View logs:"
echo "   docker compose logs -f [service-name]"
echo ""


