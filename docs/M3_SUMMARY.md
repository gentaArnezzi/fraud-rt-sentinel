# Milestone 3 (M3) - Drift & Quality - Completion Summary

## ✅ Completed Tasks

### 1. PSI/KS Calculation Algorithms
- ✅ Implemented PSI (Population Stability Index) calculation in `src/drift_monitor.py`
  - Bins-based histogram comparison
  - Thresholds: <0.1 (GREEN), 0.1-0.25 (AMBER), ≥0.25 (RED)
- ✅ Implemented KS (Kolmogorov-Smirnov) statistic calculation
  - Empirical CDF comparison
  - Thresholds: <0.1 (GREEN), 0.1-0.2 (AMBER), ≥0.2 (RED)
- ✅ Added traffic-light status functions (`get_psi_status`, `get_ks_status`)

### 2. Drift Monitoring Job
- ✅ Created `drift_monitoring_job.py` that:
  - Retrieves baseline transactions (last 7 days from alerts)
  - Retrieves current transactions (last 1 hour from alerts)
  - Calculates PSI/KS for monitored features:
    - `amount` (transaction amount)
    - `is_crypto_merchant` (boolean feature)
  - Writes metrics to TimescaleDB (`metrics_tx` table)
  - Supports running via `make drift-monitor`

### 3. Drift Monitor Module
- ✅ Created `DriftMonitor` class in `src/drift_monitor.py`
  - Feature extraction from transactions
  - Batch drift calculation
  - Support for numeric and boolean features

### 4. Database Integration
- ✅ Drift metrics stored in `metrics_tx` table:
  - `psi_{feature}` metrics with labels (status, baseline_count, current_count)
  - `ks_{feature}` metrics with labels (status, baseline_count, current_count)
- ✅ Metrics are time-series data in TimescaleDB hypertable

### 5. API Endpoints
- ✅ Added `GET /api/drift` endpoint:
  - Query parameters: `feature` (optional), `range` (1h, 24h, 7d)
  - Returns drift metrics grouped by feature
  - Includes latest PSI/KS values and status
  - Returns time-series data for charts

### 6. Frontend Dashboard
- ✅ Updated `/app/drift` page with:
  - Real-time drift metrics display
  - PSI and KS charts (using Recharts)
  - Traffic-light status indicators (GREEN/AMBER/RED)
  - Feature cards showing:
    - Latest PSI value and status
    - Latest KS value and status
    - Time-series charts for both metrics
  - Auto-refresh every 60 seconds
  - Empty state with instructions to run drift monitoring job

### 7. Dependencies
- ✅ Added `numpy==1.24.3` to `jobs/flink/requirements.txt` for statistical calculations

### 8. Makefile Integration
- ✅ Added `drift-monitor` target to run drift monitoring job:
  ```bash
  make drift-monitor
  ```

## 📊 Features Monitored

Currently monitoring:
1. **amount**: Transaction amount distribution
2. **is_crypto_merchant**: Boolean feature for crypto merchant transactions

## 🔄 How It Works

1. **Baseline Collection**: Uses last 7 days of transaction data from alerts payload
2. **Current Collection**: Uses last 1 hour of transaction data from alerts payload
3. **Calculation**: Compares distributions using PSI and KS statistics
4. **Storage**: Writes metrics to TimescaleDB every time job runs
5. **Visualization**: Dashboard displays metrics with traffic-light status

## 🚀 Usage

### Run Drift Monitoring Job
```bash
make drift-monitor
```

### View Drift Dashboard
Navigate to `http://localhost:3000/drift` to see:
- PSI/KS metrics per feature
- Time-series charts
- Traffic-light status indicators

### API Usage
```bash
# Get all drift metrics (last 24h)
curl "http://localhost:8000/api/drift?range=24h" \
  -H "Authorization: Bearer dev-token"

# Get drift for specific feature
curl "http://localhost:8000/api/drift?feature=amount&range=7d" \
  -H "Authorization: Bearer dev-token"
```

## 📝 Notes

- Drift monitoring job should be run periodically (e.g., hourly via cron)
- Baseline period is configurable (currently 7 days)
- Current period is configurable (currently 1 hour)
- Features to monitor can be extended in `DriftMonitor.features_to_monitor`
- Metrics are stored with labels for additional metadata

## 🔮 Future Enhancements (Out of Scope for M3)

- Automated hourly scheduling (cron job)
- Alerting when drift exceeds thresholds
- More features to monitor (e.g., country, merchant_category)
- Model prediction drift (if ML models are added)
- Data quality checks (Great Expectations integration)

