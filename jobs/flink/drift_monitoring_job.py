"""
Drift Monitoring Job

This job calculates PSI/KS metrics for transaction features by comparing
current distribution with baseline distribution.
Runs hourly to detect data drift.
"""
import os
import sys
import json
import logging
import psycopg2
from datetime import datetime, timedelta
from typing import List, Dict, Any

# Add /app to path for imports
sys.path.insert(0, '/app')
from src.drift_monitor import DriftMonitor, calculate_psi, calculate_ks, get_psi_status, get_ks_status

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


class DriftMonitoringJob:
    """Job to monitor data drift."""
    
    def __init__(self, db_url: str = None):
        """Initialize drift monitoring job."""
        self.db_url = db_url or os.getenv(
            "DATABASE_URL",
            "postgresql://fraud_user:fraud_pass@localhost:5432/fraud_db",
        )
        self.monitor = DriftMonitor()
        self.features_to_monitor = ["amount", "is_crypto_merchant"]
    
    def get_baseline_transactions(self, days: int = 7) -> List[Dict[str, Any]]:
        """
        Get baseline transactions from alerts payload (last N days, excluding last hour).
        This uses alerts as a proxy for transaction data.
        If no data in the specified range, use older data as fallback.
        """
        conn = psycopg2.connect(self.db_url)
        cursor = conn.cursor()
        
        try:
            # Get transactions from alerts payload (last 7 days, but EXCLUDE last 1 hour)
            # This ensures baseline is different from current
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            exclude_after = datetime.utcnow() - timedelta(hours=1)
            
            cursor.execute("""
                SELECT payload
                FROM alerts
                WHERE created_at >= %s AND created_at < %s
                ORDER BY created_at DESC
                LIMIT 1000
            """, (cutoff_date, exclude_after))
            
            transactions = []
            for row in cursor.fetchall():
                payload = row[0]
                if isinstance(payload, dict):
                    transactions.append(payload)
                elif isinstance(payload, str):
                    transactions.append(json.loads(payload))
            
            # If no baseline data found, use older data (before current window) as fallback
            if not transactions:
                logger.warning("No baseline data in specified range, using older data as fallback")
                cursor.execute("""
                    SELECT payload
                    FROM alerts
                    WHERE created_at < %s
                    ORDER BY created_at DESC
                    LIMIT 1000
                """, (exclude_after,))
                
                for row in cursor.fetchall():
                    payload = row[0]
                    if isinstance(payload, dict):
                        transactions.append(payload)
                    elif isinstance(payload, str):
                        transactions.append(json.loads(payload))
            
            logger.info(f"Retrieved {len(transactions)} baseline transactions")
            return transactions
            
        except Exception as e:
            logger.error(f"Error getting baseline transactions: {e}")
            return []
        finally:
            cursor.close()
            conn.close()
    
    def get_current_transactions(self, hours: int = 1) -> List[Dict[str, Any]]:
        """Get current transactions from alerts payload (last N hours)."""
        conn = psycopg2.connect(self.db_url)
        cursor = conn.cursor()
        
        try:
            # Get recent transactions from alerts payload
            cutoff_date = datetime.utcnow() - timedelta(hours=hours)
            
            cursor.execute("""
                SELECT payload
                FROM alerts
                WHERE created_at >= %s
                ORDER BY created_at DESC
                LIMIT 1000
            """, (cutoff_date,))
            
            transactions = []
            for row in cursor.fetchall():
                payload = row[0]
                if isinstance(payload, dict):
                    transactions.append(payload)
                elif isinstance(payload, str):
                    transactions.append(json.loads(payload))
            
            logger.info(f"Retrieved {len(transactions)} current transactions")
            return transactions
            
        except Exception as e:
            logger.error(f"Error getting current transactions: {e}")
            return []
        finally:
            cursor.close()
            conn.close()
    
    def write_drift_metrics(self, metrics: List[Dict[str, Any]]):
        """Write drift metrics to TimescaleDB."""
        conn = psycopg2.connect(self.db_url)
        cursor = conn.cursor()
        
        try:
            ts = datetime.utcnow()
            
            for metric in metrics:
                feature = metric["feature"]
                
                # Write PSI metric
                cursor.execute("""
                    INSERT INTO metrics_tx (ts, metric, value, labels)
                    VALUES (%s, %s, %s, %s)
                """, (
                    ts,
                    f"psi_{feature}",
                    metric["psi"],
                    json.dumps({
                        "feature": feature,
                        "status": metric["psi_status"],
                        "baseline_count": metric["baseline_count"],
                        "current_count": metric["current_count"],
                    })
                ))
                
                # Write KS metric
                cursor.execute("""
                    INSERT INTO metrics_tx (ts, metric, value, labels)
                    VALUES (%s, %s, %s, %s)
                """, (
                    ts,
                    f"ks_{feature}",
                    metric["ks"],
                    json.dumps({
                        "feature": feature,
                        "status": metric["ks_status"],
                        "baseline_count": metric["baseline_count"],
                        "current_count": metric["current_count"],
                    })
                ))
            
            conn.commit()
            logger.info(f"Written {len(metrics) * 2} drift metrics to database")
            
        except Exception as e:
            conn.rollback()
            logger.error(f"Error writing drift metrics: {e}")
            raise
        finally:
            cursor.close()
            conn.close()
    
    def run(self):
        """Run drift monitoring job."""
        logger.info("Starting drift monitoring job...")
        
        try:
            # Get baseline and current transactions
            baseline_txs = self.get_baseline_transactions(days=7)
            current_txs = self.get_current_transactions(hours=1)
            
            if not baseline_txs:
                logger.warning("No baseline transactions found, skipping drift calculation")
                return
            
            if not current_txs:
                logger.warning("No current transactions found, skipping drift calculation")
                return
            
            # Calculate drift metrics for each feature
            all_metrics = []
            for feature in self.features_to_monitor:
                metrics = self.monitor.calculate_drift_metrics(
                    baseline_txs,
                    current_txs,
                    feature
                )
                all_metrics.append(metrics)
                
                logger.info(
                    f"Feature {feature}: PSI={metrics['psi']:.4f} ({metrics['psi_status']}), "
                    f"KS={metrics['ks']:.4f} ({metrics['ks_status']})"
                )
            
            # Write metrics to database
            self.write_drift_metrics(all_metrics)
            
            logger.info("Drift monitoring job completed successfully")
            
        except Exception as e:
            logger.error(f"Error in drift monitoring job: {e}", exc_info=True)
            raise


if __name__ == "__main__":
    job = DriftMonitoringJob()
    job.run()

