"""Transaction event model for fraud detection."""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Dict, Any


@dataclass
class Transaction:
    """Transaction event schema matching fraud.v1.Transaction Avro schema."""
    event_id: str
    ts: datetime
    user_id: str
    account_id: str
    card_id: Optional[str] = None
    merchant_id: str = ""
    merchant_category: str = ""
    amount: float = 0.0
    currency: str = "USD"
    country: str = ""
    channel: str = ""
    device_id: Optional[str] = None
    ip: Optional[str] = None
    is_crypto_merchant: bool = False

    def to_dict(self) -> Dict[str, Any]:
        """Convert transaction to dictionary."""
        return {
            "event_id": self.event_id,
            "ts": self.ts.isoformat(),
            "user_id": self.user_id,
            "account_id": self.account_id,
            "card_id": self.card_id,
            "merchant_id": self.merchant_id,
            "merchant_category": self.merchant_category,
            "amount": self.amount,
            "currency": self.currency,
            "country": self.country,
            "channel": self.channel,
            "device_id": self.device_id,
            "ip": self.ip,
            "is_crypto_merchant": self.is_crypto_merchant,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Transaction":
        """Create transaction from dictionary."""
        # Parse timestamp
        if isinstance(data.get("ts"), str):
            ts = datetime.fromisoformat(data["ts"].replace("Z", "+00:00"))
        else:
            ts = data.get("ts", datetime.utcnow())

        return cls(
            event_id=data["event_id"],
            ts=ts,
            user_id=data["user_id"],
            account_id=data["account_id"],
            card_id=data.get("card_id"),
            merchant_id=data.get("merchant_id", ""),
            merchant_category=data.get("merchant_category", ""),
            amount=float(data.get("amount", 0.0)),
            currency=data.get("currency", "USD"),
            country=data.get("country", ""),
            channel=data.get("channel", ""),
            device_id=data.get("device_id"),
            ip=data.get("ip"),
            is_crypto_merchant=bool(data.get("is_crypto_merchant", False)),
        )



