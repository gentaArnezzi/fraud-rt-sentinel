"""Redis feature enrichment for fraud detection."""
import redis
import json
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta


class RedisFeatureEnricher:
    """Enriches transactions with features from Redis."""

    def __init__(self, redis_url: str = "redis://localhost:6379/0"):
        """Initialize Redis client."""
        self.redis_client = redis.from_url(redis_url, decode_responses=True)

    def enrich(
        self, transaction: Dict[str, Any], feature_configs: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Enrich transaction with features from Redis.
        
        Args:
            transaction: Transaction data
            feature_configs: List of feature configurations from rule
            
        Returns:
            Dictionary of feature names to values
        """
        features = {}

        for feature_config in feature_configs:
            feature_name = feature_config.get("name")
            source = feature_config.get("source", "redis")
            key_template = feature_config.get("key")

            if source != "redis" or not key_template or not feature_name:
                continue

            # Resolve key template (e.g., "card:{card_id}:count_5m")
            redis_key = self._resolve_key(key_template, transaction)

            # Get feature value from Redis
            feature_value = self._get_feature_value(redis_key, feature_config)
            features[feature_name] = feature_value

            # Update Redis counters/features based on transaction
            self._update_features(redis_key, transaction, feature_config)

        return features

    def _resolve_key(self, key_template: str, transaction: Dict[str, Any]) -> str:
        """Resolve key template with transaction data."""
        key = key_template
        for field, value in transaction.items():
            key = key.replace(f"{{{field}}}", str(value))
        return key

    def _get_feature_value(self, redis_key: str, feature_config: Dict[str, Any]) -> Any:
        """Get feature value from Redis."""
        feature_type = feature_config.get("type", "count")

        if feature_type == "count":
            # Get count from Redis
            count = self.redis_client.get(redis_key)
            return int(count) if count else 0
        elif feature_type == "sum":
            # Get sum from Redis
            sum_value = self.redis_client.get(redis_key)
            return float(sum_value) if sum_value else 0.0
        elif feature_type == "exists":
            # Check if key exists
            return self.redis_client.exists(redis_key) > 0
        else:
            # Default: get as string
            value = self.redis_client.get(redis_key)
            return value if value else None

    def _update_features(
        self, redis_key: str, transaction: Dict[str, Any], feature_config: Dict[str, Any]
    ):
        """Update Redis features based on transaction."""
        feature_type = feature_config.get("type", "count")
        window_sec = feature_config.get("window_sec", 300)  # Default 5 minutes

        if feature_type == "count":
            # Increment count with expiration
            pipe = self.redis_client.pipeline()
            pipe.incr(redis_key)
            pipe.expire(redis_key, window_sec)
            pipe.execute()
        elif feature_type == "sum":
            # Add amount to sum
            amount = float(transaction.get("amount", 0))
            pipe = self.redis_client.pipeline()
            pipe.incrbyfloat(redis_key, amount)
            pipe.expire(redis_key, window_sec)
            pipe.execute()

    def get_transaction_count(
        self, card_id: str, window_seconds: int = 300
    ) -> int:
        """Get transaction count for a card in the last window."""
        key = f"card:{card_id}:count_{window_seconds}"
        count = self.redis_client.get(key)
        return int(count) if count else 0

    def increment_transaction_count(
        self, card_id: str, window_seconds: int = 300
    ):
        """Increment transaction count for a card."""
        key = f"card:{card_id}:count_{window_seconds}"
        pipe = self.redis_client.pipeline()
        pipe.incr(key)
        pipe.expire(key, window_seconds)
        pipe.execute()

    def close(self):
        """Close Redis connection."""
        self.redis_client.close()



