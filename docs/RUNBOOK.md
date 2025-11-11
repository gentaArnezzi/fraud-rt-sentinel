# Incident Runbook

This document provides step-by-step procedures for common incidents and operational tasks.

## Table of Contents

1. [High Latency](#high-latency)
2. [Kafka Consumer Lag](#kafka-consumer-lag)
3. [High Alert Rate](#high-alert-rate)
4. [Data Drift Detected](#data-drift-detected)
5. [Rule Not Triggering](#rule-not-triggering)
6. [API Errors](#api-errors)
7. [Database Connection Issues](#database-connection-issues)

---

## High Latency

**Symptoms:**
- p99 latency > 200ms
- Alerts taking longer than expected to appear

**Investigation Steps:**

1. Check current latency metrics:
   ```bash
   curl "http://localhost:8000/api/metrics?metric=latency_ms&range=1h" \
     -H "Authorization: Bearer dev-token"
   ```

2. Check Flink job logs:
   ```bash
   docker compose -f docker-compose.dev.yml logs flink-job --tail 100
   ```

3. Check Redis performance:
   ```bash
   docker compose -f docker-compose.dev.yml exec redis redis-cli INFO stats
   ```

4. Check database performance:
   ```bash
   docker compose -f docker-compose.dev.yml exec postgres psql -U fraud_user -d fraud_db -c "
     SELECT COUNT(*) as active_connections FROM pg_stat_activity;
   "
   ```

**Resolution:**

- If Redis is slow: Check Redis memory usage, consider scaling
- If database is slow: Check for long-running queries, optimize indexes
- If Kafka is slow: Check consumer lag, consider increasing partitions
- If Flink job is slow: Check CPU/memory usage, consider scaling

**Prevention:**
- Monitor latency metrics continuously
- Set up alerts for latency > 200ms
- Regular performance testing

---

## Kafka Consumer Lag

**Symptoms:**
- Consumer lag > 1.5s
- Alerts delayed
- Backlog of unprocessed transactions

**Investigation Steps:**

1. Check Kafka consumer lag:
   ```bash
   docker compose -f docker-compose.dev.yml exec kafka kafka-consumer-groups \
     --bootstrap-server localhost:9092 \
     --group fraud-detection \
     --describe
   ```

2. Check Flink job status:
   ```bash
   docker compose -f docker-compose.dev.yml ps flink-job
   ```

3. Check Kafka topic partitions:
   ```bash
   docker compose -f docker-compose.dev.yml exec kafka kafka-topics \
     --bootstrap-server localhost:9092 \
     --describe \
     --topic transactions.v1
   ```

**Resolution:**

- Scale Flink job: Increase parallelism or add more consumers
- Increase Kafka partitions: More partitions = more parallelism
- Check for stuck consumers: Restart Flink job if needed
- Optimize processing: Review rule evaluation performance

**Prevention:**
- Monitor consumer lag continuously
- Set up alerts for lag > 1.5s
- Auto-scale consumers based on lag

---

## High Alert Rate

**Symptoms:**
- Unusually high number of alerts
- Dashboard showing spike in alerts/min

**Investigation Steps:**

1. Check alert rate metrics:
   ```bash
   curl "http://localhost:8000/api/metrics?metric=alerts_per_min&range=24h" \
     -H "Authorization: Bearer dev-token"
   ```

2. Check recent alerts:
   ```bash
   curl "http://localhost:8000/api/alerts?limit=100&status=open" \
     -H "Authorization: Bearer dev-token"
   ```

3. Check which rules are triggering:
   ```bash
   docker compose -f docker-compose.dev.yml exec postgres psql -U fraud_user -d fraud_db -c "
     SELECT rule_id, COUNT(*) as count 
     FROM alerts 
     WHERE created_at >= NOW() - INTERVAL '1 hour'
     GROUP BY rule_id 
     ORDER BY count DESC;
   "
   ```

**Resolution:**

- Review rule logic: Check if rules are too sensitive
- Check for data anomalies: Review transaction patterns
- Temporarily disable problematic rules if needed
- Adjust rule thresholds if appropriate

**Prevention:**
- Monitor alert rate trends
- Set up alerts for unusual spikes
- Regular rule review and tuning

---

## Data Drift Detected

**Symptoms:**
- PSI/KS metrics showing AMBER or RED status
- Dashboard showing drift warnings

**Investigation Steps:**

1. Check drift metrics:
   ```bash
   curl "http://localhost:8000/api/drift?range=24h" \
     -H "Authorization: Bearer dev-token"
   ```

2. Run drift monitoring job:
   ```bash
   make drift-monitor
   ```

3. Compare baseline vs current distributions:
   - Review feature distributions in dashboard
   - Check for changes in transaction patterns

**Resolution:**

- Investigate root cause: Check for data source changes
- Update baseline if change is expected
- Adjust rules if needed for new data patterns
- Document drift in incident log

**Prevention:**
- Run drift monitoring regularly (hourly)
- Set up alerts for drift > threshold
- Regular review of feature distributions

---

## Rule Not Triggering

**Symptoms:**
- Expected alerts not appearing
- Rule enabled but no matches

**Investigation Steps:**

1. Check rule status:
   ```bash
   curl "http://localhost:8000/api/rules" \
     -H "Authorization: Bearer dev-token"
   ```

2. Verify rule is activated:
   ```bash
   docker compose -f docker-compose.dev.yml exec postgres psql -U fraud_user -d fraud_db -c "
     SELECT rule_id, version, enabled, activated_at 
     FROM rules 
     WHERE rule_id = 'R_HIGH_AMOUNT_CRYPTO';
   "
   ```

3. Test rule manually:
   - Generate test transaction matching rule conditions
   - Check if alert is generated

4. Check rule evaluation logs:
   ```bash
   docker compose -f docker-compose.dev.yml logs flink-job | grep -i rule
   ```

**Resolution:**

- Activate rule if not activated
- Verify rule conditions match transaction data
- Check for typos in rule YAML
- Reload rules: `make load-rules-dev`

**Prevention:**
- Test rules before activation
- Monitor rule evaluation in logs
- Regular rule validation

---

## API Errors

**Symptoms:**
- API returning 500 errors
- Dashboard showing "Failed to fetch"

**Investigation Steps:**

1. Check API logs:
   ```bash
   docker compose -f docker-compose.dev.yml logs api --tail 100
   ```

2. Check API health:
   ```bash
   curl http://localhost:8000/health
   ```

3. Check database connection:
   ```bash
   docker compose -f docker-compose.dev.yml exec api python -c "
     import psycopg2
     conn = psycopg2.connect('postgresql://fraud_user:fraud_pass@postgres:5432/fraud_db')
     print('Database connection OK')
   "
   ```

**Resolution:**

- Restart API service: `docker compose -f docker-compose.dev.yml restart api`
- Check database connectivity
- Review error logs for specific errors
- Check for missing dependencies

**Prevention:**
- Monitor API health continuously
- Set up alerts for API errors
- Regular health checks

---

## Database Connection Issues

**Symptoms:**
- Cannot connect to database
- Timeout errors
- Connection pool exhausted

**Investigation Steps:**

1. Check database status:
   ```bash
   docker compose -f docker-compose.dev.yml ps postgres
   ```

2. Check database logs:
   ```bash
   docker compose -f docker-compose.dev.yml logs postgres --tail 100
   ```

3. Test connection:
   ```bash
   docker compose -f docker-compose.dev.yml exec postgres psql -U fraud_user -d fraud_db -c "SELECT 1;"
   ```

4. Check connection count:
   ```bash
   docker compose -f docker-compose.dev.yml exec postgres psql -U fraud_user -d fraud_db -c "
     SELECT COUNT(*) as connections FROM pg_stat_activity;
   "
   ```

**Resolution:**

- Restart database if needed
- Check for connection leaks
- Increase connection pool size if needed
- Check database disk space

**Prevention:**
- Monitor database connections
- Set up alerts for connection issues
- Regular database maintenance

---

## General Troubleshooting Commands

```bash
# Check all service status
docker compose -f docker-compose.dev.yml ps

# View logs for all services
docker compose -f docker-compose.dev.yml logs --tail 50

# Restart all services
docker compose -f docker-compose.dev.yml restart

# Check resource usage
docker stats

# Database shell
make db-shell

# Redis CLI
make redis-cli

# Kafka topics
make kafka-topics
```

---

## Emergency Contacts

- **On-Call Engineer**: [Your contact]
- **Database Admin**: [Contact]
- **Infrastructure Team**: [Contact]

---

## Incident Response Process

1. **Identify**: Recognize the incident from alerts or reports
2. **Assess**: Determine severity and impact
3. **Investigate**: Follow runbook steps to identify root cause
4. **Resolve**: Apply fixes from runbook
5. **Document**: Record incident details and resolution
6. **Review**: Post-mortem for major incidents

---

Last Updated: 2025-11-11

