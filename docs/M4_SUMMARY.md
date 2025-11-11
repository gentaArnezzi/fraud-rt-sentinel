# Milestone 4 (M4) - Replay & Runbook - Completion Summary

## ✅ Completed Tasks

### 1. Parquet Storage Mechanism
- ✅ Created `ParquetWriter` class in `src/parquet_writer.py`
  - Writes transactions to Parquet files
  - Partitioned by date and hour (`date=YYYY-MM-DD/hour=HH.parquet`)
  - Schema matches transaction structure
  - Supports batch writing
- ✅ Added `pyarrow==14.0.1` to requirements

### 2. Replay CLI Tool
- ✅ Created `tools/replay_incident.py`:
  - Reads transactions from Parquet files
  - Filters by time range and optional filters (merchant_id, user_id)
  - Replays to Kafka at configurable speed (1x to 100x)
  - Maintains relative timing between transactions
  - Progress logging

### 3. Replay API Endpoint
- ✅ Updated `POST /api/replay` endpoint:
  - Accepts time range (from, to)
  - Accepts speed multiplier (1-100)
  - Accepts optional filters
  - Returns job ID and status
  - Provides CLI command for actual execution

### 4. Replay Frontend Page
- ✅ Updated `/app/replay` page:
  - Time range selector (datetime-local inputs)
  - Speed multiplier input
  - Trigger replay button
  - Result display with CLI command
  - Instructions and how-it-works section
  - Error handling

### 5. SLO Dashboard Page
- ✅ Created `/app/slo` page:
  - SLO status cards for:
    - End-to-End p99 Latency (< 200ms)
    - API Availability (≥ 99.9%)
    - Kafka Consumer Lag (p99 < 1.5s)
    - Throughput (≥ 2k EPS)
  - Traffic-light status indicators (GREEN/AMBER/RED)
  - Latency chart with SLO target line
  - Throughput chart with SLO target line
  - Error budget information
  - Auto-refresh every 60 seconds

### 6. Runbook Documentation
- ✅ Created `docs/RUNBOOK.md` with procedures for:
  - High Latency
  - Kafka Consumer Lag
  - High Alert Rate
  - Data Drift Detected
  - Rule Not Triggering
  - API Errors
  - Database Connection Issues
  - General troubleshooting commands
  - Incident response process

### 7. UI Components
- ✅ Created `components/ui/alert.tsx` for Alert component
  - Supports default and destructive variants
  - AlertTitle and AlertDescription sub-components

## 📊 Features

### Replay Functionality
- Read transactions from Parquet files (or alerts payload as fallback)
- Filter by time range, merchant, user
- Replay at configurable speed (1x to 100x)
- Maintain relative timing between events

### SLO Monitoring
- Real-time SLO status tracking
- Visual indicators (GREEN/AMBER/RED)
- Historical charts with target lines
- Error budget tracking

### Runbook
- Step-by-step procedures for common incidents
- Investigation commands
- Resolution steps
- Prevention strategies

## 🚀 Usage

### Replay Incident
```bash
# Via API (creates job)
curl -X POST "http://localhost:8000/api/replay?from=2025-11-11T10:00:00Z&to=2025-11-11T11:00:00Z&speed=10" \
  -H "Authorization: Bearer dev-token"

# Via CLI (actual execution)
docker compose -f docker-compose.dev.yml exec flink-job python /app/tools/replay_incident.py \
  --from 2025-11-11T10:00:00Z \
  --to 2025-11-11T11:00:00Z \
  --speed 10 \
  --kafka-bootstrap kafka:29092
```

### View SLO Dashboard
Navigate to `http://localhost:3000/slo` to see:
- SLO status for all objectives
- Latency and throughput charts
- Error budget information

### Access Runbook
See `docs/RUNBOOK.md` for detailed incident response procedures.

## 📝 Notes

- Parquet storage uses local filesystem (`/data/parquet`) - can be mounted as volume
- Replay tool can read from Parquet or use alerts payload as fallback
- SLO metrics are calculated from TimescaleDB metrics
- Runbook provides operational procedures for common incidents

## 🔮 Future Enhancements (Out of Scope for M4)

- Background job execution for replay (currently requires CLI)
- Real-time error budget calculation
- Automated incident response
- Integration with alerting systems (PagerDuty, etc.)
- Parquet storage in object storage (S3, GCS)

