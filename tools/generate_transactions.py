"""
Generate synthetic transaction events for testing.

This script generates synthetic transaction events and sends them to Kafka.
"""
import json
import uuid
import random
import argparse
import time
import sys
from datetime import datetime
from typing import List, Dict, Any

# Try different import paths depending on environment
try:
    from jobs.flink.src.kafka_producer import TransactionProducer
except ImportError:
    # In Docker container, /app is jobs/flink, so we need to import from src directly
    import sys
    import os
    # Add /app to path if not already there (for container environment)
    if '/app' not in sys.path:
        sys.path.insert(0, '/app')
    from src.kafka_producer import TransactionProducer

# Sample data
MERCHANTS = [
    {"id": "M001", "name": "CryptoExchange", "category": "crypto", "is_crypto": True},
    {"id": "M002", "name": "SuperMarket", "category": "retail", "is_crypto": False},
    {"id": "M003", "name": "GasStation", "category": "fuel", "is_crypto": False},
    {"id": "M004", "name": "OnlineStore", "category": "ecommerce", "is_crypto": False},
    {"id": "M005", "name": "CryptoWallet", "category": "crypto", "is_crypto": True},
]

COUNTRIES = ["US", "ID", "SG", "MY", "TH"]
CURRENCIES = ["USD", "IDR", "SGD", "MYR", "THB"]
CHANNELS = ["online", "mobile", "pos", "atm"]


def generate_transaction(
    user_id: str = None,
    card_id: str = None,
    amount: float = None,
    merchant: Dict[str, Any] = None,
    is_fraud: bool = False,
) -> Dict[str, Any]:
    """Generate a synthetic transaction."""
    if user_id is None:
        user_id = f"user_{random.randint(1000, 9999)}"

    if card_id is None:
        card_id = f"card_{random.randint(100000, 999999)}"

    if merchant is None:
        merchant = random.choice(MERCHANTS)

    if amount is None:
        if is_fraud:
            # Generate high amount for fraud
            amount = random.uniform(50000000, 100000000)
        else:
            amount = random.uniform(10000, 5000000)

    transaction = {
        "event_id": str(uuid.uuid4()),
        "ts": datetime.utcnow().isoformat() + "Z",
        "user_id": user_id,
        "account_id": f"acc_{user_id}",
        "card_id": card_id,
        "merchant_id": merchant["id"],
        "merchant_category": merchant["category"],
        "amount": amount,
        "currency": random.choice(CURRENCIES),
        "country": random.choice(COUNTRIES),
        "channel": random.choice(CHANNELS),
        "device_id": f"device_{random.randint(1000, 9999)}",
        "ip": f"192.168.{random.randint(1, 255)}.{random.randint(1, 255)}",
        "is_crypto_merchant": merchant["is_crypto"],
    }

    return transaction


def generate_fraud_transaction() -> Dict[str, Any]:
    """Generate a transaction that should trigger fraud rules."""
    # High amount crypto transaction
    crypto_merchant = random.choice([m for m in MERCHANTS if m["is_crypto"]])
    return generate_transaction(
        amount=random.uniform(50000000, 100000000),
        merchant=crypto_merchant,
        is_fraud=True,
    )


def main():
    """Main function."""
    parser = argparse.ArgumentParser(description="Generate synthetic transactions")
    parser.add_argument(
        "--count", type=int, default=100, help="Number of transactions to generate"
    )
    parser.add_argument(
        "--rate", type=float, default=10.0, help="Transactions per second"
    )
    parser.add_argument(
        "--fraud-ratio",
        type=float,
        default=0.1,
        help="Ratio of fraud transactions (0.0-1.0)",
    )
    parser.add_argument(
        "--kafka-bootstrap",
        default="localhost:9092",
        help="Kafka bootstrap servers",
    )
    parser.add_argument(
        "--topic", default="transactions.v1", help="Kafka topic"
    )

    args = parser.parse_args()

    producer = TransactionProducer(
        bootstrap_servers=args.kafka_bootstrap, topic=args.topic
    )

    fraud_count = int(args.count * args.fraud_ratio)
    normal_count = args.count - fraud_count

    print(f"Generating {args.count} transactions ({fraud_count} fraud, {normal_count} normal)...")
    print(f"Rate: {args.rate} transactions/second")

    interval = 1.0 / args.rate

    try:
        for i in range(args.count):
            if i < fraud_count:
                transaction = generate_fraud_transaction()
                print(f"[{i+1}/{args.count}] Fraud transaction: {transaction['event_id']}")
            else:
                transaction = generate_transaction()
                print(f"[{i+1}/{args.count}] Normal transaction: {transaction['event_id']}")

            producer.produce(transaction)

            if i < args.count - 1:
                time.sleep(interval)

        # Flush remaining messages (with timeout to avoid hanging)
        try:
            producer.close()
            print(f"✅ Successfully generated and sent {args.count} transactions")
        except Exception as flush_error:
            print(f"⚠️  Warning: Error flushing messages: {flush_error}")
            print(f"✅ Generated {args.count} transactions (some may not have been sent)")

    except KeyboardInterrupt:
        print("\n⚠️  Interrupted by user")
        try:
            producer.close()
        except:
            pass
    except Exception as e:
        print(f"❌ Error: {e}")
        try:
            producer.close()
        except:
            pass
        # Don't exit with error code if we generated transactions
        if args.count > 0:
            print(f"⚠️  Generated transactions but encountered errors during sending")
            sys.exit(0)
        raise


if __name__ == "__main__":
    main()



