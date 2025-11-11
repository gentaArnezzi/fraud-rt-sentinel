"""Database sinks for alerts and metrics."""
import psycopg2
from psycopg2.extras import execute_values
from typing import Dict, Any, List
from datetime import datetime
import json
import uuid


class AlertSink:
    """Sink for writing alerts to PostgreSQL."""

    def __init__(self, connection_string: str):
        """Initialize database connection."""
        self.conn = psycopg2.connect(connection_string)
        self.conn.autocommit = False

    def write_alert(
        self,
        event_id: str,
        rule_id: str,
        score: float,
        severity: str,
        payload: Dict[str, Any],
    ) -> str:
        """Write alert to database."""
        alert_id = str(uuid.uuid4())
        cursor = self.conn.cursor()

        try:
            cursor.execute(
                """
                INSERT INTO alerts (alert_id, event_id, rule_id, score, severity, payload, status)
                VALUES (%s, %s, %s, %s, %s, %s, 'open')
                ON CONFLICT (event_id) DO NOTHING
                RETURNING alert_id
                """,
                (alert_id, event_id, rule_id, score, severity, json.dumps(payload)),
            )
            result = cursor.fetchone()
            if result:
                self.conn.commit()
                return result[0]
            else:
                # Alert already exists
                self.conn.rollback()
                return None
        except Exception as e:
            self.conn.rollback()
            raise e
        finally:
            cursor.close()

    def write_alerts_batch(self, alerts: List[Dict[str, Any]]):
        """Write multiple alerts in a batch."""
        if not alerts:
            return

        cursor = self.conn.cursor()
        try:
            values = []
            for alert in alerts:
                alert_id = str(uuid.uuid4())
                values.append((
                    alert_id,
                    alert["event_id"],
                    alert["rule_id"],
                    alert["score"],
                    alert["severity"],
                    json.dumps(alert["payload"]),
                    "open",
                ))

            execute_values(
                cursor,
                """
                INSERT INTO alerts (alert_id, event_id, rule_id, score, severity, payload, status)
                VALUES %s
                ON CONFLICT (event_id) DO NOTHING
                """,
                values,
            )
            self.conn.commit()
        except Exception as e:
            self.conn.rollback()
            raise e
        finally:
            cursor.close()

    def close(self):
        """Close database connection."""
        self.conn.close()


class MetricsSink:
    """Sink for writing metrics to TimescaleDB."""

    def __init__(self, connection_string: str):
        """Initialize database connection."""
        self.conn = psycopg2.connect(connection_string)
        self.conn.autocommit = False

    def write_metric(
        self, metric: str, value: float, labels: Dict[str, Any] = None, ts: datetime = None
    ):
        """Write a single metric."""
        if ts is None:
            ts = datetime.utcnow()

        if labels is None:
            labels = {}

        cursor = self.conn.cursor()
        try:
            cursor.execute(
                """
                INSERT INTO metrics_tx (ts, metric, value, labels)
                VALUES (%s, %s, %s, %s)
                """,
                (ts, metric, value, json.dumps(labels)),
            )
            self.conn.commit()
        except Exception as e:
            self.conn.rollback()
            raise e
        finally:
            cursor.close()

    def write_metrics_batch(self, metrics: List[Dict[str, Any]]):
        """Write multiple metrics in a batch."""
        if not metrics:
            return

        cursor = self.conn.cursor()
        try:
            values = []
            for metric in metrics:
                ts = metric.get("ts", datetime.utcnow())
                metric_name = metric["metric"]
                value = metric["value"]
                labels = metric.get("labels", {})
                values.append((ts, metric_name, value, json.dumps(labels)))

            execute_values(
                cursor,
                """
                INSERT INTO metrics_tx (ts, metric, value, labels)
                VALUES %s
                """,
                values,
            )
            self.conn.commit()
        except Exception as e:
            self.conn.rollback()
            raise e
        finally:
            cursor.close()

    def close(self):
        """Close database connection."""
        self.conn.close()



