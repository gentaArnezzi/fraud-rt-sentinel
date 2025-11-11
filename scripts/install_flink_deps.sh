#!/bin/bash

# Install Flink job dependencies in development mode

set -e

echo "📦 Installing Flink job dependencies..."

docker compose -f docker-compose.dev.yml exec -T flink-job sh -c "
  # Install system dependencies if needed
  if [ ! -f /root/.installed/.deps_installed ]; then
    echo 'Installing system dependencies...' &&
    apt-get update -qq &&
    apt-get install -y -qq gcc postgresql-client > /dev/null 2>&1 &&
    mkdir -p /root/.installed &&
    touch /root/.installed/.deps_installed;
  fi &&
  
  # Install Python dependencies if needed
  if [ ! -f /root/.installed/.pip_deps_installed ]; then
    echo 'Installing Python dependencies...' &&
    pip install --no-cache-dir -r requirements.txt &&
    touch /root/.installed/.pip_deps_installed;
  else
    echo 'Python dependencies already installed (skipping)';
  fi
"

echo "✅ Dependencies installed!"

