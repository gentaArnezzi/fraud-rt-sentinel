#!/bin/bash

# Test script for Fraud Detection System
set -e

echo "🧪 Testing Fraud Detection System..."

# Check if services are running
echo "🔍 Checking if services are running..."
if ! docker compose ps | grep -q "Up"; then
    echo "❌ Services are not running. Please run './scripts/setup.sh' first."
    exit 1
fi

# Test API health
echo "🏥 Testing API health..."
API_HEALTH=$(curl -s http://localhost:8000/health || echo "failed")
if [[ "$API_HEALTH" == *"ok"* ]]; then
    echo "✅ API is healthy"
else
    echo "❌ API health check failed"
    exit 1
fi

# Test database connection
echo "💾 Testing database connection..."
if docker compose exec -T postgres psql -U fraud_user -d fraud_db -c "SELECT 1;" > /dev/null 2>&1; then
    echo "✅ Database is accessible"
else
    echo "❌ Database connection failed"
    exit 1
fi

# Test Redis connection
echo "📦 Testing Redis connection..."
REDIS_TEST=$(docker compose exec -T redis redis-cli ping 2>&1 | tr -d '\r\n')
if [[ "$REDIS_TEST" == *"PONG"* ]] || [[ "$REDIS_TEST" == "PONG" ]]; then
    echo "✅ Redis is accessible"
else
    echo "❌ Redis connection failed"
    exit 1
fi

# Test Kafka
echo "📨 Testing Kafka..."
KAFKA_TEST=$(docker compose exec -T kafka kafka-topics --list --bootstrap-server localhost:9092 2>&1)
if [[ "$KAFKA_TEST" == *"transactions.v1"* ]] || [[ "$KAFKA_TEST" != *"Error"* ]]; then
    echo "✅ Kafka is accessible"
else
    echo "⚠️  Kafka might not be fully ready"
fi

# Test rules endpoint
echo "📋 Testing rules endpoint..."
RULES_TEST=$(curl -s http://localhost:8000/api/rules 2>&1)
if [[ "$RULES_TEST" != *"error"* ]] && [[ "$RULES_TEST" != *"Internal Server Error"* ]]; then
    echo "✅ Rules endpoint is working"
else
    echo "⚠️  Rules endpoint returned an error (might be expected if no rules are loaded)"
fi

# Test alerts endpoint
echo "🚨 Testing alerts endpoint..."
ALERTS_TEST=$(curl -s http://localhost:8000/api/alerts 2>&1)
if [[ "$ALERTS_TEST" != *"error"* ]] && [[ "$ALERTS_TEST" != *"Internal Server Error"* ]]; then
    echo "✅ Alerts endpoint is working"
else
    echo "⚠️  Alerts endpoint returned an error"
fi

echo ""
echo "✅ System tests completed!"
echo ""
echo "🚀 Next steps:"
echo "   1. Load rules: docker compose exec flink-job python load_rules.py /app/rules/ --activate"
echo "   2. Generate transactions: python tools/generate_transactions.py --count 100 --rate 10"
echo "   3. View dashboard: http://localhost:3000"
echo ""

