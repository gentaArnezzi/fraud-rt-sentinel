#!/bin/bash

# Quick fix: Install minimal dependencies for load_rules.py
# This is useful when the full requirements.txt installation fails due to memory issues

set -e

echo "🔧 Quick fix: Installing minimal dependencies for load_rules.py..."

docker compose -f docker-compose.dev.yml exec -T flink-job sh -c "
  echo 'Installing pyyaml and psycopg2-binary...' &&
  pip install --no-cache-dir pyyaml==6.0.1 psycopg2-binary==2.9.9 &&
  echo '✅ Minimal dependencies installed!'
"

echo "✅ Quick fix complete! You can now run: make load-rules-dev"

