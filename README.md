# Mercado Pago Net-Settlement Liquidity Auditor (MERCADOPAGO)

Automates the reconciliation of net settlements by calculating the exact impact of D+0, D+14, and D+30 liberation cycles against real-time PIX and Checkout Pro fees, identifying discrepancies between expected net payouts and actual bank deposits.

- **Live Cloud Console & OAuth Install:** https://www.cronorio.com.br/platform-hub/apps/mercadopago/mercado-pago-net-settlement-liquidity-audito
- **REST Execution Endpoint:** `https://www.cronorio.com.br/platform-hub/api/mercadopago/mercado-pago-net-settlement-liquidity-audito/execute`
- **Webhook Receiver:** `https://www.cronorio.com.br/platform-hub/webhooks/mercadopago/mercado-pago-net-settlement-liquidity-audito`
- **Commercial License (Stripe / PIX):** https://www.cronorio.com.br/venture-studio/apps/mercado-pago-net-settlement-liquidity-audito/checkout.php?plan=Pro&amount=79

## Run Tests Locally
```bash
pytest test_handler.py -v
```
