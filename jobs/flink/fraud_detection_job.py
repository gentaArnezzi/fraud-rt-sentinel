"""
Fraud Detection Streaming Job

This job consumes transaction events from Kafka, evaluates fraud rules,
enriches with Redis features, and sinks alerts to PostgreSQL and metrics to TimescaleDB.
"""
import os
import json
import logging
from datetime import datetime
from typing import Dict, Any, List
import time

from src.transaction import Transaction
from src.rules_engine import RuleEvaluator, Rule
from src.redis_enrichment import RedisFeatureEnricher
from src.database_sinks import AlertSink, MetricsSink
from src.kafka_consumer import TransactionConsumer

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


class FraudDetectionJob:
    """Main fraud detection streaming job."""

    def __init__(self):
        """Initialize job with connections."""
        # Configuration from environment
        kafka_bootstrap = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
        kafka_topic = os.getenv("KAFKA_TOPIC", "transactions.v1")
        redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
        db_url = os.getenv(
            "DATABASE_URL",
            "postgresql://fraud_user:fraud_pass@localhost:5432/fraud_db",
        )

        # Initialize components
        self.consumer = TransactionConsumer(
            bootstrap_servers=kafka_bootstrap, topic=kafka_topic
        )
        self.redis_enricher = RedisFeatureEnricher(redis_url=redis_url)
        self.alert_sink = AlertSink(connection_string=db_url)
        self.metrics_sink = MetricsSink(connection_string=db_url)
        self.rules_engine = RuleEvaluator()

        # Metrics
        self.processed_count = 0
        self.alert_count = 0
        self.start_time = time.time()
        self.last_metrics_time = time.time()

        # Load rules from database
        self._load_rules()
        
        # Setup rule reload timer (reload every 60 seconds)
        self.last_rules_reload = time.time()
        self.rules_reload_interval = 60

    def _load_rules(self):
        """Load active rules from database."""
        import psycopg2
        import yaml
        import json

        db_url = os.getenv(
            "DATABASE_URL",
            "postgresql://fraud_user:fraud_pass@localhost:5432/fraud_db",
        )
        
        try:
            conn = psycopg2.connect(db_url)
            cursor = conn.cursor()

            # Get activated rules
            cursor.execute(
                """
                SELECT rule_id, version, name, dsl, enabled
                FROM rules
                WHERE enabled = true
                AND activated_at IS NOT NULL
                ORDER BY rule_id, activated_at DESC
                """
            )

            # Clear existing rules
            self.rules_engine.rules.clear()
            
            rules_dict = {}
            for row in cursor.fetchall():
                rule_id, version, name, dsl, enabled = row
                if rule_id not in rules_dict:
                    # Use the latest activated version
                    # dsl is already a dict (JSONB)
                    if isinstance(dsl, str):
                        dsl = json.loads(dsl)
                    
                    rule_dict = {
                        "id": rule_id,
                        "name": name,
                        "version": version,
                        "enabled": enabled,
                        **dsl,
                    }
                    try:
                        rule = Rule.from_dict(rule_dict)
                        self.rules_engine.add_rule(rule)
                        rules_dict[rule_id] = rule
                        logger.info(f"Loaded rule: {rule_id} v{version}")
                    except Exception as e:
                        logger.error(f"Failed to parse rule {rule_id} v{version}: {e}")

            logger.info(f"Loaded {len(rules_dict)} rules")
            
        except psycopg2.OperationalError as e:
            logger.warning(f"Database not ready yet: {e}")
        except Exception as e:
            logger.error(f"Failed to load rules: {e}", exc_info=True)
        finally:
            if 'cursor' in locals():
                cursor.close()
            if 'conn' in locals():
                conn.close()

    def process_transaction(self, transaction_data: Dict[str, Any]):
        """Process a single transaction."""
        try:
            start_time = time.time()

            # Parse transaction
            transaction = Transaction.from_dict(transaction_data)
            tx_dict = transaction.to_dict()

            # Get all unique enrich features from all rules
            all_enrich_features = []
            for rule in self.rules_engine.rules.values():
                if rule.enrich_features:
                    for feature in rule.enrich_features:
                        # Check if feature is already in list (by name)
                        feature_names = [f.get("name") for f in all_enrich_features]
                        if feature.get("name") not in feature_names:
                            all_enrich_features.append(feature)

            # Enrich with Redis features
            features = {}
            if all_enrich_features:
                features = self.redis_enricher.enrich(tx_dict, all_enrich_features)

            # Evaluate rules
            matched_rules = self.rules_engine.evaluate(tx_dict, features)

            # Process matched rules
            alerts = []
            for matched_rule in matched_rules:
                rule_id = matched_rule["rule_id"]
                severity = matched_rule["severity"]
                score = matched_rule["score"]

                # Check if we should emit alert
                should_emit = any(
                    action.get("type") == "emit_alert"
                    for action in matched_rule["actions"]
                )

                if should_emit:
                    # Write alert to database
                    alert_id = self.alert_sink.write_alert(
                        event_id=transaction.event_id,
                        rule_id=rule_id,
                        score=score,
                        severity=severity,
                        payload=tx_dict,
                    )
                    if alert_id:
                        alerts.append(alert_id)
                        self.alert_count += 1
                        logger.info(
                            f"Alert generated: {alert_id} for event {transaction.event_id} "
                            f"by rule {rule_id}"
                        )

            # Calculate processing latency
            processing_time_ms = (time.time() - start_time) * 1000

            # Write metrics
            self.metrics_sink.write_metric(
                metric="latency_ms",
                value=processing_time_ms,
                labels={"event_id": transaction.event_id},
            )

            self.processed_count += 1

            # Write throughput metrics periodically
            current_time = time.time()
            if current_time - self.last_metrics_time >= 60:  # Every minute
                self._write_periodic_metrics()
                self.last_metrics_time = current_time

            # Reload rules periodically (hot-reload)
            if current_time - self.last_rules_reload >= self.rules_reload_interval:
                self._load_rules()
                self.last_rules_reload = current_time

        except Exception as e:
            logger.error(f"Error processing transaction: {e}", exc_info=True)
            # Write error metric
            try:
                self.metrics_sink.write_metric(
                    metric="error_count",
                    value=1,
                    labels={"error_type": type(e).__name__},
                )
            except:
                pass

    def _write_periodic_metrics(self):
        """Write periodic metrics."""
        # Calculate alerts per minute
        elapsed_minutes = (time.time() - self.start_time) / 60
        if elapsed_minutes > 0:
            alerts_per_min = self.alert_count / elapsed_minutes
            self.metrics_sink.write_metric(
                metric="alerts_per_min",
                value=alerts_per_min,
                labels={},
            )

        # Write throughput
        elapsed_seconds = time.time() - self.start_time
        if elapsed_seconds > 0:
            events_per_sec = self.processed_count / elapsed_seconds
            self.metrics_sink.write_metric(
                metric="throughput_eps",
                value=events_per_sec,
                labels={},
            )

    def run(self):
        """Run the streaming job."""
        logger.info("Starting fraud detection job...")
        logger.info(f"Loaded {len(self.rules_engine.rules)} rules")

        try:
            self.consumer.consume(self.process_transaction, timeout=1.0)
        except KeyboardInterrupt:
            logger.info("Job interrupted")
        finally:
            self.shutdown()

    def shutdown(self):
        """Shutdown job and close connections."""
        logger.info("Shutting down fraud detection job...")
        self._write_periodic_metrics()
        self.consumer.close()
        self.redis_enricher.close()
        self.alert_sink.close()
        self.metrics_sink.close()
        logger.info("Job shutdown complete")


if __name__ == "__main__":
    job = FraudDetectionJob()
    job.run()

