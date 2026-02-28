# Trading Guide

This guide covers the complete trading flow, from discovery to execution.

## Trading Flow Overview

```
1. Browse/Search Markets   →  GET /v1/markets
2. Get Price Quote         →  POST /v1/trading/quote
3a. Prepare Transaction    →  POST /v1/trading/prepare  (client-side signing)
3b. Execute Trade          →  POST /v1/trading/execute   (server-side signing)
4. Track Positions         →  GET /v1/positions
```

## Step 1: Find Markets

### Browse by platform
```bash
GET /v1/markets?platform=polymarket&active=true&limit=20
```

### Search across all platforms
```bash
GET /v1/markets?search=bitcoin&limit=10
```

### Get specific market details
```bash
GET /v1/markets/polymarket/0x1234...
```

### Check the order book
```bash
GET /v1/markets/polymarket/0x1234.../orderbook?outcome=yes
```

## Step 2: Get a Quote

Before trading, get a quote to see current pricing:

```json
POST /v1/trading/quote

{
  "platform": "polymarket",
  "market_id": "0x1234...",
  "outcome": "yes",      // "yes" or "no"
  "side": "buy",         // "buy" or "sell"
  "amount": 100.0        // in collateral token (e.g., USDC)
}
```

The response tells you:
- **input_amount** — How much collateral you'll spend
- **expected_output** — How many outcome tokens you'll receive
- **price_per_token** — Current price (0-1 scale)
- **price_impact** — How much your trade moves the price
- **fee_amount** — The 0.5% platform fee
- **expires_at** — When this quote expires

## Step 3: Execute the Trade

### Option A: Prepare + Client-Side Signing (Recommended)

This is the most secure approach. You receive unsigned transactions and sign them with your own wallet.

```json
POST /v1/trading/prepare

{
  "platform": "polymarket",
  "market_id": "0x1234...",
  "outcome": "yes",
  "side": "buy",
  "amount": 100.0,
  "wallet_address": "0xYourWallet"
}
```

Response includes an array of `transactions` to sign and broadcast:

```json
{
  "transactions": [
    {
      "to": "0xUSDCContract",
      "data": "0x095ea7b3...",
      "value": "0",
      "gas": "60000",
      "chain_id": 137,
      "description": "Approve USDC spending"
    },
    {
      "to": "0xExchangeContract",
      "data": "0x...",
      "value": "0",
      "gas": "350000",
      "chain_id": 137,
      "description": "Place buy order for YES tokens"
    }
  ]
}
```

Sign each transaction with your wallet (ethers.js, web3.py, etc.) and broadcast to the appropriate chain.

### Option B: Server-Side Signing

For simplicity, provide your private key and Spredd signs and broadcasts for you. The key is used in-memory only and never stored.

```json
POST /v1/trading/execute

{
  "platform": "polymarket",
  "market_id": "0x1234...",
  "outcome": "yes",
  "side": "buy",
  "amount": 100.0,
  "wallet_address": "0xYourWallet",
  "private_key": "0xYourPrivateKey"
}
```

### Private Key Formats

| Chain | Format | Example |
|-------|--------|---------|
| **EVM** (Polygon, BSC, Base, etc.) | Hex with `0x` prefix | `0x4c0883a69102937d...` |
| **Solana** | Base58 encoded | `5MaiiCavjCmn9Hs1o3eznqDEhRwxo7...` |

## Step 4: Track Positions

Positions are automatically created when you execute a buy trade.

```bash
GET /v1/positions?platform=polymarket&status=open
```

Each position tracks:
- **token_amount** — How many outcome tokens you hold
- **avg_entry_price** — Cost-basis averaged entry price
- **current_price** — Latest market price

## Cross-Platform Arbitrage

Find spread opportunities automatically:

```bash
GET /v1/arbitrage?min_spread=0.03
```

This compares the same markets across all platforms and returns pairs where you can buy low on one platform and sell high on another.

## Fees

A flat 0.5% (50 basis points) fee is applied to all trades. This is included in the `fee_amount` field of every quote and execute response.

## Supported Trading Pairs

| Platform | Side | Notes |
|----------|------|-------|
| **Kalshi** | Buy/Sell | Solana-based, requires USDC on Solana |
| **Polymarket** | Buy/Sell | Polygon-based, requires USDC on Polygon |
| **Myriad** | Buy/Sell | Abstract-based, requires USDC.e |
| **Opinion** | Buy/Sell | BSC-based, requires USDT |
| **Limitless** | Buy/Sell | Base-based, requires USDC on Base |

## Error Handling for Trades

| Error | Cause | Solution |
|-------|-------|---------|
| `400: "Invalid private key"` | Wrong format or chain mismatch | Check key format for the platform's chain |
| `400: "Insufficient balance"` | Not enough collateral in wallet | Fund your wallet with the right token |
| `500: "Trade execution failed"` | On-chain tx reverted | Check wallet balance, increase gas |
| `429: "Trade rate limit exceeded"` | Too many trades per minute | Wait and retry, or upgrade tier |
