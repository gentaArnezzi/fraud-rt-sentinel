"""
Parquet writer for storing raw transactions for replay.
Stores transactions in Parquet format partitioned by date.
"""
import os
import pyarrow as pa
import pyarrow.parquet as pq
from datetime import datetime
from typing import Dict, Any, List
import logging

logger = logging.getLogger(__name__)


class ParquetWriter:
    """Write transactions to Parquet files for replay."""
    
    def __init__(self, base_path: str = "/data/parquet"):
        """Initialize Parquet writer."""
        self.base_path = base_path
        os.makedirs(base_path, exist_ok=True)
        
        # Define schema for transactions
        self.schema = pa.schema([
            pa.field('event_id', pa.string()),
            pa.field('ts', pa.timestamp('us', tz='UTC')),
            pa.field('user_id', pa.string()),
            pa.field('account_id', pa.string()),
            pa.field('card_id', pa.string()),
            pa.field('merchant_id', pa.string()),
            pa.field('merchant_category', pa.string()),
            pa.field('amount', pa.float64()),
            pa.field('currency', pa.string()),
            pa.field('country', pa.string()),
            pa.field('channel', pa.string()),
            pa.field('device_id', pa.string()),
            pa.field('ip', pa.string()),
            pa.field('is_crypto_merchant', pa.bool_()),
        ])
    
    def write_transaction(self, transaction: Dict[str, Any]):
        """Write a single transaction to Parquet file."""
        try:
            # Parse timestamp
            if isinstance(transaction.get('ts'), str):
                ts = datetime.fromisoformat(transaction['ts'].replace('Z', '+00:00'))
            else:
                ts = transaction.get('ts', datetime.utcnow())
            
            # Create record
            record = {
                'event_id': transaction.get('event_id', ''),
                'ts': ts,
                'user_id': transaction.get('user_id', ''),
                'account_id': transaction.get('account_id', ''),
                'card_id': transaction.get('card_id') or '',
                'merchant_id': transaction.get('merchant_id', ''),
                'merchant_category': transaction.get('merchant_category', ''),
                'amount': float(transaction.get('amount', 0.0)),
                'currency': transaction.get('currency', 'USD'),
                'country': transaction.get('country', ''),
                'channel': transaction.get('channel', ''),
                'device_id': transaction.get('device_id') or '',
                'ip': transaction.get('ip') or '',
                'is_crypto_merchant': bool(transaction.get('is_crypto_merchant', False)),
            }
            
            # Get date partition
            date_str = ts.strftime('%Y-%m-%d')
            partition_path = os.path.join(self.base_path, f'date={date_str}')
            os.makedirs(partition_path, exist_ok=True)
            
            # File path (hourly partition)
            hour_str = ts.strftime('%H')
            file_path = os.path.join(partition_path, f'hour={hour_str}.parquet')
            
            # Create table
            table = pa.Table.from_pydict(record, schema=self.schema)
            
            # Write to Parquet (append if exists)
            if os.path.exists(file_path):
                existing_table = pq.read_table(file_path)
                combined_table = pa.concat_tables([existing_table, table])
                pq.write_table(combined_table, file_path, schema=self.schema)
            else:
                pq.write_table(table, file_path, schema=self.schema)
            
            logger.debug(f"Written transaction {record['event_id']} to {file_path}")
            
        except Exception as e:
            logger.error(f"Error writing transaction to Parquet: {e}", exc_info=True)
    
    def write_batch(self, transactions: List[Dict[str, Any]]):
        """Write a batch of transactions to Parquet files."""
        for transaction in transactions:
            self.write_transaction(transaction)

