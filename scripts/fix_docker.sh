#!/bin/bash

# Script to fix common Docker issues

echo "🔧 Fixing Docker issues..."

# Check Docker status
echo "📊 Checking Docker status..."
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker Desktop and try again."
    exit 1
fi

echo "✅ Docker is running"

# Clean up Docker
echo "🧹 Cleaning up Docker..."
docker system prune -f

# Check disk space
echo "💾 Checking disk space..."
df -h | head -5

# Restart Docker services (if possible)
echo "🔄 Restarting Docker services..."
docker compose down 2>/dev/null || true

echo ""
echo "✅ Docker cleanup complete"
echo ""
echo "📋 Next steps:"
echo "   1. If you're on macOS, try restarting Docker Desktop"
echo "   2. Free up disk space if needed"
echo "   3. Try starting services again: docker compose up -d"
echo ""


