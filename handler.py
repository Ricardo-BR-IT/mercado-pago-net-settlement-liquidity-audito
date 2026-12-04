import json
import hashlib
import hmac
import re
from datetime import datetime, timezone, timedelta
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, Optional

class MercadoPagoAuditor:
    """Core logic for Mercado Pago Net-Settlement Liquidity Auditor."""
    
    PIX_FEE = Decimal("0.0099")
    
    @staticmethod
    def calculate_net(gross: Decimal, fee_pct: Decimal, is_pix: bool) -> Decimal:
        """Calculates net amount using precise financial rounding."""
        fee_rate = Decimal("0.0099") if is_pix else (fee_pct / Decimal("100"))
        fee = (gross * fee_rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        return (gross - fee).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    @staticmethod
    def validate_payload(payload: Dict[str, Any], required: list) -> None:
        for field in required:
            if field not in payload:
                raise ValueError(f"Missing required field: {field}")

    @classmethod
    def reconcile(cls, data: Dict[str, Any]) -> Dict[str, Any]:
        gross = Decimal(str(data["gross_amount"]))
        fee_pct = Decimal(str(data["fee_percentage"]))
        actual = Decimal(str(data["actual_deposit_amount"]))
        expected = cls.calculate_net(gross, fee_pct, data.get("is_pix_transaction", False))
        variance = (actual - expected).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        return {
            "expected_net": float(expected),
            "actual_net": float(actual),
            "variance": float(variance),
            "status": "MATCH" if variance == 0 else "DISCREPANCY_DETECTED"
        }

    @classmethod
    def forecast(cls, data: Dict[str, Any]) -> Dict[str, Any]:
        days = int(data.get("liberation_days", 14))
        gross = Decimal(str(data["gross_amount"]))
        # Anticipation cost: 0.05% per day of liberation cycle
        cost = (gross * (Decimal("0.0005") * days)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        return {
            "liberation_date": (datetime.now(timezone.utc) + timedelta(days=days)).isoformat(),
            "estimated_cost": float(cost),
            "net_payout": float((gross - cost).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
        }

def execute_action(action: str, payload: Dict[str, Any], tenant_ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Executes domain-specific financial reconciliation actions."""
    auditor = MercadoPagoAuditor()
    
    if action == "reconcile_settlement_variance":
        auditor.validate_payload(payload, ["gross_amount", "fee_percentage", "actual_deposit_amount"])
        return auditor.reconcile(payload)
    
    elif action == "calculate_effective_liberation_cost":
        auditor.validate_payload(payload, ["gross_amount", "liberation_days"])
        return auditor.forecast(payload)
    
    elif action == "generate_payout_forecast_report":
        return {
            "report_id": hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()[:12], 
            "generated_at": datetime.now(timezone.utc).isoformat()
        }
    
    return {"error": "Unknown action", "action": action}

def handle_webhook(event_type: str, payload: Dict[str, Any], tenant_ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Classifies and processes Mercado Pago webhooks."""
    handled_events = ["payment.updated", "invoice.payment_failed", "order.created"]
    
    if event_type not in handled_events:
        return {"handled": False, "event_type": event_type, "reason": "unsupported_event"}
    
    result = {
        "handled": True,
        "event_type": event_type,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "action_taken": "reconciliation_queued" if event_type == "payment.updated" else "alert_triggered"
    }
    
    if tenant_ctx.get("access_token"):
        result["sync_status"] = "ready_for_api_sync"
        
    return result

def verify_hmac(secret: str, message: str, signature: str) -> bool:
    """Verifies Mercado Pago webhook HMAC signatures."""
    computed = hmac.new(secret.encode(), message.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(computed, signature)