# Quick Start - Development Mode (No Build Required) ⚡

## Problem Solved

**Build Docker images di local terlalu berat** → Solusi: **Gunakan Docker Hub images, tidak perlu build!**

## Solution

Sekarang ada **3 mode** untuk menjalankan sistem:

1. **Development Mode** ⭐ (RECOMMENDED) - Tidak perlu build, menggunakan Docker Hub
2. **Production Mode** - Build images lokal (untuk production/CI)
3. **Lightweight Mode** - Hanya infrastructure, run apps lokal

## Quick Start (Development Mode)

```bash
# 1. Start services (tidak perlu build!)
make up-dev

# 2. Wait 60 seconds (first run install dependencies)
sleep 60

# 3. Install dependencies (if not already installed)
make install-flink-deps

# 4. Load rules
make load-rules-dev

# 5. Create Kafka topic
docker compose -f docker-compose.dev.yml exec kafka kafka-topics --create \
    --bootstrap-server localhost:9092 \
    --topic transactions.v1 \
    --partitions 1 \
    --replication-factor 1

# 6. Generate test data
make generate-tx-dev COUNT=100 RATE=10

# 7. View dashboard
open http://localhost:3000
```

## How It Works

- ✅ Menggunakan base images dari Docker Hub (`python:3.11-slim`, `node:20-alpine`)
- ✅ Mount code sebagai volumes (hot-reload)
- ✅ Install dependencies on first run (cached untuk run berikutnya)
- ✅ Tidak perlu build images
- ✅ Lebih cepat dan ringan

## Commands

```bash
# Start development mode
make up-dev

# Stop development mode
make down-dev

# View logs
docker compose -f docker-compose.dev.yml logs -f [service-name]

# Check status
docker compose -f docker-compose.dev.yml ps
```

## Files Created

- `docker-compose.dev.yml` - Development mode compose file
- `docker-compose.light.yml` - Lightweight mode compose file
- `scripts/setup_dev.sh` - Development setup script
- `README_DOCKER_MODES.md` - Complete documentation

## Benefits

| Before | After (Dev Mode) |
|--------|------------------|
| ❌ Build images (lambat, berat) | ✅ No build (cepat, ringan) |
| ❌ Error jika Docker corrupt | ✅ Tidak perlu build, lebih aman |
| ❌ Butuh banyak resources | ✅ Minimal resources |
| ❌ Perlu waktu lama | ✅ Start cepat |

## Troubleshooting

### Error: ModuleNotFoundError: No module named 'yaml'

**Solusi:**
```bash
# Quick fix (RECOMMENDED) - Installs only minimal dependencies needed for load_rules.py
make quick-fix-yaml

# Kemudian load rules
make load-rules-dev
```

**Note:** `make load-rules-dev` sekarang otomatis install minimal dependencies jika belum terinstall, jadi biasanya tidak perlu manual install lagi.

### Error 137 saat install-flink-deps (Out of Memory)

Jika `make install-flink-deps` gagal dengan Error 137 (karena package `apache-flink-libraries` terlalu besar ~230MB):

```bash
# Gunakan quick fix untuk install minimal dependencies saja
make quick-fix-yaml

# Kemudian load rules (akan bekerja dengan minimal deps)
make load-rules-dev
```

**Note:** Untuk menjalankan `load_rules.py`, tidak perlu install semua Flink dependencies. Hanya perlu `pyyaml` dan `psycopg2-binary`.

### Dependencies belum terinstall

Jika saat menjalankan `make load-rules-dev` muncul error tentang module tidak ditemukan:

```bash
# Quick fix (fastest)
make quick-fix-yaml

# Atau tunggu container selesai install dependencies (60-90 detik)
# Dependencies akan terinstall otomatis saat container start
```

### Error: ModuleNotFoundError: No module named 'jobs' saat generate transactions

Jika saat menjalankan `python tools/generate_transactions.py` muncul error `ModuleNotFoundError: No module named 'jobs'`:

**Solusi:**
```bash
# Gunakan make command untuk dev mode (RECOMMENDED)
make generate-tx-dev COUNT=100 RATE=10

# Atau dengan fraud ratio
make generate-tx-dev COUNT=100 RATE=10 FRAUD_RATIO=0.2
```

**Note:** Script `generate_transactions.py` harus dijalankan di dalam Docker container karena memerlukan akses ke modul `jobs.flink`. Command `make generate-tx-dev` akan otomatis:
- Install `confluent-kafka` jika belum terinstall
- Menjalankan script di dalam container dengan PYTHONPATH yang benar
- Menggunakan kafka bootstrap server yang benar (`kafka:29092`)

### Error: Failed to fetch di localhost:3000

Jika saat membuka `localhost:3000` muncul error "Failed to fetch" atau "TypeError: Failed to fetch":

**Kemungkinan penyebab:**
1. API container tidak running
2. Dependencies API belum terinstall dengan benar

**Solusi:**
```bash
# 1. Check status API container
docker compose -f docker-compose.dev.yml ps api

# 2. Jika status "exited" atau "created", restart API
docker compose -f docker-compose.dev.yml restart api

# 3. Atau stop dan start ulang
docker compose -f docker-compose.dev.yml stop api
docker compose -f docker-compose.dev.yml rm -f api
docker compose -f docker-compose.dev.yml up -d api

# 4. Check logs untuk melihat error
docker compose -f docker-compose.dev.yml logs api --tail 50

# 5. Tunggu beberapa detik sampai API ready, lalu refresh browser
```

**Note:** Jika error terkait `redis==5.0.1` tidak tersedia, sudah diperbaiki di `requirements.txt` menjadi `redis==5.0.0`.

## Documentation

📖 **Lihat [README_DOCKER_MODES.md](./README_DOCKER_MODES.md) untuk penjelasan lengkap.**

---

**Intinya**: Gunakan `make up-dev` untuk development - tidak perlu build, lebih cepat, lebih ringan! 🚀



