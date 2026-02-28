# Quick Start

Get up and running with the Spredd Terminal API in 5 minutes.

## Step 1: Create Your Account

```bash
curl -X POST https://api.spreddterminal.com/v1/auth/signup \
  -H "Content-Type: application/json" \
  -d '{"email": "you@company.com", "company_name": "Your Company"}'
```

Save the `account_id` from the response.

## Step 2: Generate an API Key

```bash
curl -X POST https://api.spreddterminal.com/v1/auth/api-keys \
  -H "Content-Type: application/json" \
  -d '{"account_id": "YOUR_ACCOUNT_ID", "tier": "free"}'
```

**Save your API key immediately** — it's only shown once.

## Step 3: Browse Markets

```bash
curl "https://api.spreddterminal.com/v1/markets?platform=polymarket&limit=5" \
  -H "X-API-Key: sprdd_pk_..."
```

## Step 4: Get a Price Quote

```bash
curl -X POST https://api.spreddterminal.com/v1/trading/quote \
  -H "X-API-Key: sprdd_pk_..." \
  -H "Content-Type: application/json" \
  -d '{
    "platform": "polymarket",
    "market_id": "MARKET_ID_FROM_STEP_3",
    "outcome": "yes",
    "side": "buy",
    "amount": 10.0
  }'
```

## Step 5: Execute a Trade

Use the **Prepare** flow for client-side signing (recommended):

```bash
curl -X POST https://api.spreddterminal.com/v1/trading/prepare \
  -H "X-API-Key: sprdd_pk_..." \
  -H "Content-Type: application/json" \
  -d '{
    "platform": "polymarket",
    "market_id": "MARKET_ID",
    "outcome": "yes",
    "side": "buy",
    "amount": 10.0,
    "wallet_address": "0xYourWallet"
  }'
```

Or use the **Execute** flow for server-side signing:

```bash
curl -X POST https://api.spreddterminal.com/v1/trading/execute \
  -H "X-API-Key: sprdd_pk_..." \
  -H "Content-Type: application/json" \
  -d '{
    "platform": "polymarket",
    "market_id": "MARKET_ID",
    "outcome": "yes",
    "side": "buy",
    "amount": 10.0,
    "wallet_address": "0xYourWallet",
    "private_key": "0xYourPrivateKey"
  }'
```

> Private keys are used in-memory only and never stored.

## Available Tiers

| Tier | RPM | TPM | Best For |
|------|-----|-----|----------|
| `free` | 60 | 5 | Testing |
| `builder` | 300 | 30 | Production apps |
| `pro` | 1000 | 100 | High-frequency |
| `feed` | 3000 | 0 | Data pipelines |

## Next Steps

- [Full API Reference](api-reference.md) — All endpoints documented
- [Trading Guide](trading-guide.md) — Deep dive into the trading flow
- [WebSocket Feed](websocket-feed.md) — Real-time streaming
