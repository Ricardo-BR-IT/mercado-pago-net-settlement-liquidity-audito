import pytest
from decimal import Decimal
from handler import execute_action, handle_webhook

def test_reconcile_settlement_variance_success():
    """Test standard reconciliation logic with provided sample payload."""
    payload = {
        "gross_amount": 1500.50,
        "fee_percentage": 3.99,
        "actual_deposit_amount": 1440.68,
        "is_pix_transaction": False
    }
    result = execute_action("reconcile_settlement_variance", payload, {})
    
    # 1500.50 * 0.0399 = 59.86995 -> 59.87 (rounded)
    # 1500.50 - 59.87 = 1440.63
    # Variance: 1440.68 - 1440.63 = 0.05
    assert result["status"] == "DISCREPANCY_DETECTED"
    assert result["expected_net"] == 1440.63
    assert result["actual_net"] == 1440.68
    assert result["variance"] == 0.05

def test_calculate_effective_liberation_cost_edge_cases():
    """Test forecast logic with zero and high-value B2B inputs."""
    # Zero days case
    payload_zero = {"gross_amount": 1000.00, "liberation_days": 0}
    res_zero = execute_action("calculate_effective_liberation_cost", payload_zero, {})
    assert res_zero["estimated_cost"] == 0.00
    assert res_zero["net_payout"] == 1000.00

    # High value case
    payload_high = {"gross_amount": 100000.00, "liberation_days": 30}
    # 100000 * (0.0005 * 30) = 100000 * 0.015 = 1500.00
    res_high = execute_action("calculate_effective_liberation_cost", payload_high, {})
    assert res_high["estimated_cost"] == 1500.00
    assert res_high["net_payout"] == 98500.00

def test_generate_payout_forecast_report_consistency():
    """Verify report generation produces deterministic IDs."""
    payload = {"merchant_id": "MERC-999", "period": "Q4-2023"}
    res1 = execute_action("generate_payout_forecast_report", payload, {})
    res2 = execute_action("generate_payout_forecast_report", payload, {})
    
    assert "report_id" in res1
    assert res1["report_id"] == res2["report_id"]
    assert len(res1["report_id"]) == 12

def test_handle_webhook_logic():
    """Verify webhook classification and context-aware sync status."""
    # Valid event
    res = handle_webhook("payment.updated", {"id": "123"}, {"access_token": "secret"})
    assert res["handled"] is True
    assert res["action_taken"] == "reconciliation_queued"
    assert res["sync_status"] == "ready_for_api_sync"

    # Unsupported event
    res_bad = handle_webhook("unknown.event", {}, {})
    assert res_bad["handled"] is False
    assert res_bad["reason"] == "unsupported_event"

def test_resilience_and_validation():
    """Test error handling for missing fields and invalid actions."""
    # Missing required fields
    with pytest.raises(ValueError, match="Missing required field"):
        execute_action("reconcile_settlement_variance", {"gross_amount": 100}, {})
    
    # Unknown action
    res = execute_action("invalid_action", {}, {})
    assert "error" in res
    assert res["action"] == "invalid_action"

def test_pix_fee_logic():
    """Verify PIX transaction fee is hardcoded to 0.99% regardless of fee_percentage."""
    payload = {
        "gross_amount": 1000.00,
        "fee_percentage": 99.00, # Should be ignored for PIX
        "actual_deposit_amount": 990.10,
        "is_pix_transaction": True
    }
    # 1000 * 0.0099 = 9.90
    # 1000 - 9.90 = 990.10
    result = execute_action("reconcile_settlement_variance", payload, {})
    assert result["status"] == "MATCH"
    assert result["expected_net"] == 990.10