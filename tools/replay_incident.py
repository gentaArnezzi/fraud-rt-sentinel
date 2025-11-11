"""
Replay incident from Parquet files to Kafka.

This tool reads transactions from Parquet files (filtered by time range and optional filters)
and replays them to Kafka at a configurable speed.
"""
import argparse
import os
import sys
import time
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
import pyarrow.parquet as pq
import pyarrow as pa

# Add path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'jobs', 'flink'))
from src.kafka_producer import TransactionProducer

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


class IncidentReplayer:
    """Replay transactions from Parquet to Kafka."""
    
    def __init__(self, parquet_base_path: str, kafka_bootstrap: str, topic: str):
        """Initialize replayer."""
        self.parquet_base_path = parquet_base_path
        self.producer = TransactionProducer(
            bootstrap_servers=kafka_bootstrap,
            topic=topic
        )
    
    def read_parquet_files(
        self,
        from_time: datetime,
        to_time: datetime,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """Read transactions from Parquet files in time range."""
        transactions = []
        
        # Iterate through date partitions
        current_date = from_time.date()
        end_date = to_time.date()
        
        while current_date <= end_date:
            date_str = current_date.strftime('%Y-%m-%d')
            partition_path = os.path.join(self.parquet_base_path, f'date={date_str}')
            
            if not os.path.exists(partition_path):
                current_date += timedelta(days=1)
                continue
            
            # Read all Parquet files in this date partition
            for filename in os.listdir(partition_path):
                if not filename.endswith('.parquet'):
                    continue
                
                file_path = os.path.join(partition_path, filename)
                try:
                    table = pq.read_table(file_path)
                    
                    # Convert to list of dicts
                    for row in table.to_pylist():
                        # Parse timestamp
                        if isinstance(row.get('ts'), datetime):
                            tx_time = row['ts']
                        else:
                            tx_time = datetime.fromisoformat(str(row['ts']))
                        
                        # Filter by time range
                        if tx_time < from_time or tx_time > to_time:
                            continue
                        
                        # Apply filters
                        if filters:
                            if not self._matches_filters(row, filters):
                                continue
                        
                        # Convert to transaction dict
                        transaction = {
                            'event_id': row.get('event_id', ''),
                            'ts': tx_time.isoformat() + 'Z',
                            'user_id': row.get('user_id', ''),
                            'account_id': row.get('account_id', ''),
                            'card_id': row.get('card_id') or None,
                            'merchant_id': row.get('merchant_id', ''),
                            'merchant_category': row.get('merchant_category', ''),
                            'amount': float(row.get('amount', 0.0)),
                            'currency': row.get('currency', 'USD'),
                            'country': row.get('country', ''),
                            'channel': row.get('channel', ''),
                            'device_id': row.get('device_id') or None,
                            'ip': row.get('ip') or None,
                            'is_crypto_merchant': bool(row.get('is_crypto_merchant', False)),
                        }
                        
                        transactions.append(transaction)
                
                except Exception as e:
                    logger.warning(f"Error reading {file_path}: {e}")
            
            current_date += timedelta(days=1)
        
        # Sort by timestamp
        transactions.sort(key=lambda x: x['ts'])
        
        return transactions
    
    def _matches_filters(self, row: Dict[str, Any], filters: Dict[str, Any]) -> bool:
        """Check if row matches filters."""
        for key, value in filters.items():
            if key not in row:
                return False
            if row[key] != value:
                return False
        return True
    
    def replay(
        self,
        from_time: datetime,
        to_time: datetime,
        speed: int = 10,
        filters: Optional[Dict[str, Any]] = None
    ):
        """Replay transactions to Kafka."""
        logger.info(f"Reading transactions from {from_time} to {to_time}")
        
        # Read transactions
        transactions = self.read_parquet_files(from_time, to_time, filters)
        
        if not transactions:
            logger.warning("No transactions found in specified time range")
            return
        
        logger.info(f"Found {len(transactions)} transactions to replay")
        
        # Calculate original time span
        first_ts = datetime.fromisoformat(transactions[0]['ts'].replace('Z', '+00:00'))
        last_ts = datetime.fromisoformat(transactions[-1]['ts'].replace('Z', '+00:00'))
        original_duration = (last_ts - first_ts).total_seconds()
        
        # Calculate replay duration
        replay_duration = original_duration / speed if speed > 0 else 0
        
        logger.info(f"Original duration: {original_duration:.1f}s, Replay duration: {replay_duration:.1f}s (speed: {speed}x)")
        
        # Replay transactions
        start_time = time.time()
        base_time = time.time()
        
        for i, transaction in enumerate(transactions):
            # Calculate when to send this transaction
            tx_ts = datetime.fromisoformat(transaction['ts'].replace('Z', '+00:00'))
            tx_offset = (tx_ts - first_ts).total_seconds()
            target_time = base_time + (tx_offset / speed)
            
            # Wait until target time
            wait_time = target_time - time.time()
            if wait_time > 0:
                time.sleep(wait_time)
            
            # Send transaction
            try:
                self.producer.produce(transaction)
                if (i + 1) % 100 == 0:
                    logger.info(f"Replayed {i + 1}/{len(transactions)} transactions")
            except Exception as e:
                logger.error(f"Error sending transaction {transaction['event_id']}: {e}")
        
        # Flush remaining
        try:
            self.producer.close()
        except Exception as e:
            logger.warning(f"Error during flush: {e}")
        
        elapsed = time.time() - start_time
        logger.info(f"✅ Replay completed: {len(transactions)} transactions in {elapsed:.1f}s")


def main():
    """Main function."""
    parser = argparse.ArgumentParser(description="Replay incidents from Parquet to Kafka")
    parser.add_argument(
        "--from",
        type=str,
        required=True,
        dest="from_time",
        help="Start time (ISO format: 2025-11-11T10:00:00Z)",
    )
    parser.add_argument(
        "--to",
        type=str,
        required=True,
        dest="to_time",
        help="End time (ISO format: 2025-11-11T11:00:00Z)",
    )
    parser.add_argument(
        "--speed",
        type=int,
        default=10,
        help="Replay speed multiplier (default: 10x)",
    )
    parser.add_argument(
        "--parquet-path",
        type=str,
        default="/data/parquet",
        help="Base path for Parquet files",
    )
    parser.add_argument(
        "--kafka-bootstrap",
        type=str,
        default="localhost:9092",
        help="Kafka bootstrap servers",
    )
    parser.add_argument(
        "--topic",
        type=str,
        default="transactions.v1",
        help="Kafka topic",
    )
    parser.add_argument(
        "--filter-rule",
        type=str,
        help="Filter by rule_id (not implemented in Parquet, use alert payload)",
    )
    parser.add_argument(
        "--filter-merchant",
        type=str,
        help="Filter by merchant_id",
    )
    parser.add_argument(
        "--filter-user",
        type=str,
        help="Filter by user_id",
    )
    
    args = parser.parse_args()
    
    # Parse times
    from_time = datetime.fromisoformat(args.from_time.replace('Z', '+00:00'))
    to_time = datetime.fromisoformat(args.to_time.replace('Z', '+00:00'))
    
    # Build filters
    filters = {}
    if args.filter_merchant:
        filters['merchant_id'] = args.filter_merchant
    if args.filter_user:
        filters['user_id'] = args.filter_user
    
    # Create replayer
    replayer = IncidentReplayer(
        parquet_base_path=args.parquet_path,
        kafka_bootstrap=args.kafka_bootstrap,
        topic=args.topic
    )
    
    # Replay
    replayer.replay(
        from_time=from_time,
        to_time=to_time,
        speed=args.speed,
        filters=filters if filters else None
    )


if __name__ == "__main__":
    main()

