"""Kafka producer for transaction events (for testing/replay)."""
from confluent_kafka import Producer
from typing import Dict, Any, Optional, List
import json
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class TransactionProducer:
    """Kafka producer for transaction events."""

    def __init__(
        self,
        bootstrap_servers: str = "localhost:9092",
        topic: str = "transactions.v1",
    ):
        """Initialize Kafka producer."""
        self.bootstrap_servers = bootstrap_servers
        self.topic = topic

        config = {
            "bootstrap.servers": bootstrap_servers,
            "acks": "all",  # Wait for all replicas
            "retries": 3,
        }

        self.producer = Producer(config)

    def produce(self, transaction: Dict[str, Any], key: Optional[str] = None):
        """
        Produce a transaction event to Kafka.
        
        Args:
            transaction: Transaction data
            key: Optional message key (e.g., event_id)
        """
        try:
            value = json.dumps(transaction).encode("utf-8")
            message_key = key or transaction.get("event_id", "").encode("utf-8")

            self.producer.produce(
                self.topic,
                value=value,
                key=message_key,
                callback=self._delivery_callback,
            )

            # Poll to handle delivery callbacks
            self.producer.poll(0)

        except Exception as e:
            logger.error(f"Failed to produce message: {e}")
            raise

    def produce_batch(self, transactions: List[Dict[str, Any]]):
        """Produce multiple transactions."""
        for transaction in transactions:
            self.produce(transaction)

        # Wait for all messages to be delivered
        self.producer.flush()

    def _delivery_callback(self, err, msg):
        """Callback for message delivery."""
        if err:
            logger.error(f"Message delivery failed: {err}")
        else:
            logger.debug(f"Message delivered to {msg.topic()} [{msg.partition()}]")

    def close(self, timeout=10):
        """Close producer with timeout."""
        try:
            # Flush with timeout to avoid hanging
            remaining = self.producer.flush(timeout=timeout)
            if remaining > 0:
                logger.warning(f"{remaining} messages were not delivered")
        except Exception as e:
            logger.error(f"Error flushing producer: {e}")
        # Producer doesn't have explicit close, but flush ensures all messages are sent
