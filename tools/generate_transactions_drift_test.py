"""
Generate transactions with different distribution for drift testing.
This script generates transactions with HIGH amounts to test drift detection.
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
    import sys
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


def generate_high_amount_transaction() -> Dict[str, Any]:
    """Generate transaction with HIGH amount (different distribution)."""
    merchant = random.choice(MERCHANTS)
    # Generate HIGH amounts (different from normal 10k-5M range)
    amount = random.uniform(20000000, 80000000)  # 20M - 80M range
    
    transaction = {
        "event_id": str(uuid.uuid4()),
        "ts": datetime.utcnow().isoformat() + "Z",
        "user_id": f"user_{random.randint(1000, 9999)}",
        "account_id": f"acc_user_{random.randint(1000, 9999)}",
        "card_id": f"card_{random.randint(100000, 999999)}",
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


def main():
    """Main function."""
    parser = argparse.ArgumentParser(description="Generate high-amount transactions for drift testing")
    parser.add_argument(
        "--count", type=int, default=50, help="Number of transactions to generate"
    )
    parser.add_argument(
        "--rate", type=float, default=10.0, help="Transactions per second"
    )
    parser.add_argument(
        "--kafka-bootstrap",
        default="kafka:29092",
        help="Kafka bootstrap servers",
    )
    parser.add_argument(
        "--topic", default="transactions.v1", help="Kafka topic"
    )

    args = parser.parse_args()

    producer = TransactionProducer(
        bootstrap_servers=args.kafka_bootstrap, topic=args.topic
    )

    print(f"Generating {args.count} HIGH-AMOUNT transactions for drift testing...")
    print(f"Amount range: 20M - 80M (different from normal 10k-5M)")
    print(f"Rate: {args.rate} transactions/second")

    interval = 1.0 / args.rate

    try:
        for i in range(args.count):
            transaction = generate_high_amount_transaction()
            print(f"[{i+1}/{args.count}] High-amount transaction: {transaction['event_id']} (amount: {transaction['amount']:,.0f})")

            producer.produce(transaction)

            if i < args.count - 1:
                time.sleep(interval)

        # Flush remaining messages (with timeout to avoid hanging)
        try:
            producer.close()
        except Exception as e:
            print(f"⚠️  Warning during flush: {e}")

        print(f"✅ Successfully generated and sent {args.count} high-amount transactions")

    except KeyboardInterrupt:
        print("\n⚠️  Interrupted by user")
        try:
            producer.close()
        except:
            pass
        sys.exit(1)
    except Exception as e:
        print(f"❌ Error: {e}")
        try:
            producer.close()
        except:
            pass
        sys.exit(1)


if __name__ == "__main__":
    main()

