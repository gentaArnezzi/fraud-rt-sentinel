"""Kafka consumer for transaction events."""
from confluent_kafka import Consumer, KafkaError, KafkaException
from typing import Callable, Optional
import json
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class TransactionConsumer:
    """Kafka consumer for transaction events."""

    def __init__(
        self,
        bootstrap_servers: str = "localhost:9092",
        topic: str = "transactions.v1",
        group_id: str = "fraud-detection-group",
    ):
        """Initialize Kafka consumer."""
        self.bootstrap_servers = bootstrap_servers
        self.topic = topic
        self.group_id = group_id

        config = {
            "bootstrap.servers": bootstrap_servers,
            "group.id": group_id,
            "auto.offset.reset": "earliest",
            "enable.auto.commit": False,
        }

        self.consumer = Consumer(config)
        self.consumer.subscribe([topic])

    def consume(self, callback: Callable[[dict], None], timeout: float = 1.0):
        """
        Consume messages from Kafka and call callback for each message.
        
        Args:
            callback: Function to call with each message
            timeout: Timeout in seconds for polling
        """
        try:
            while True:
                msg = self.consumer.poll(timeout=timeout)

                if msg is None:
                    continue

                if msg.error():
                    if msg.error().code() == KafkaError._PARTITION_EOF:
                        # End of partition event
                        logger.debug(f"Reached end of partition {msg.partition()}")
                        continue
                    else:
                        raise KafkaException(msg.error())

                # Parse message
                try:
                    value = msg.value()
                    if value:
                        # Try to parse as JSON
                        transaction = json.loads(value.decode("utf-8"))
                        callback(transaction)
                    else:
                        logger.warning("Received message with no value")
                except json.JSONDecodeError as e:
                    logger.error(f"Failed to parse message: {e}")
                    continue

                # Commit offset after processing
                self.consumer.commit(msg)

        except KeyboardInterrupt:
            logger.info("Consumer interrupted")
        finally:
            self.close()

    def close(self):
        """Close consumer."""
        self.consumer.close()



