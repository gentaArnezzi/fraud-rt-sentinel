#!/bin/bash

# Fix Docker filesystem corruption
# For error: "readlink /var/lib/docker/overlay2: invalid argument"

echo "🔧 Fixing Docker filesystem corruption..."

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker Desktop first."
    exit 1
fi

echo "⚠️  WARNING: This will reset Docker's storage."
echo "All containers, images, and volumes will be removed."
read -p "Continue? (y/N): " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "Cancelled."
    exit 1
fi

# Stop all containers
echo "🛑 Stopping all containers..."
docker compose down 2>/dev/null || true
docker stop $(docker ps -aq) 2>/dev/null || true

# Remove all containers
echo "🗑️  Removing all containers..."
docker rm $(docker ps -aq) 2>/dev/null || true

# Remove all images
echo "🗑️  Removing all images..."
docker rmi $(docker images -q) 2>/dev/null || true

# Prune everything
echo "🧹 Cleaning up Docker..."
docker system prune -a --volumes -f

echo ""
echo "✅ Docker cleanup complete!"
echo ""
echo "📋 Next steps:"
echo "   1. Restart Docker Desktop completely"
echo "   2. Wait for Docker to fully start"
echo "   3. Run: docker compose up -d"
echo ""


