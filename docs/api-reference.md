# Spredd Terminal API Reference

**Base URL:** `https://api.spreddterminal.com`
**Version:** v1
**Authentication:** API Key via `X-API-Key` header

---

## Getting Started

### 1. Create an Account

```bash
curl -X POST https://api.spreddterminal.com/v1/auth/signup \
  -H "Content-Type: application/json" \
  -d '{
    "email": "you@company.com",
    "company_name": "Your Company"
  }'
```

**Response:**
```json
{
  "account_id": "550e8400-e29b-41d4-a716-446655440000",
  "email": "you@company.com",
  "created_at": "2026-02-28T12:00:00Z"
}
```

### 2. Generate an API Key

```bash
curl -X POST https://api.spreddterminal.com/v1/auth/api-keys \
  -H "Content-Type: application/json" \
  -d '{
    "account_id": "550e8400-e29b-41d4-a716-446655440000",
    "label": "production",
    "tier": "builder"
  }'
```

**Response:**
```json
{
  "id": "key-uuid",
  "api_key": "sprdd_pk_a1b2c3d4e5f6...",
  "key_prefix": "sprdd_pk_a1b2c3",
  "label": "production",
  "tier": "builder",
  "rate_limit_rpm": 300,
  "rate_limit_tpm": 30,
  "created_at": "2026-02-28T12:00:00Z"
}
```

> **Save your API key immediately.** It is only shown once and cannot be retrieved later.

### 3. Make Your First Request

```bash
curl https://api.spreddterminal.com/v1/platforms \
  -H "X-API-Key: sprdd_pk_a1b2c3d4e5f6..."
```

---

## Authentication

All API endpoints (except `/v1/auth/signup` and `/health`) require authentication via the `X-API-Key` header.

```
X-API-Key: sprdd_pk_a1b2c3d4e5f6...
```

API keys use the format `sprdd_pk_{64_hex_chars}` (73 characters total). Keys are hashed with SHA-256 before storage — Spredd never stores your raw key.

### Key Management

| Action | Method | Endpoint |
|--------|--------|----------|
| Create account | `POST` | `/v1/auth/signup` |
| Generate key | `POST` | `/v1/auth/api-keys` |
| List keys | `GET` | `/v1/auth/api-keys?account_id={uuid}` |
| Revoke key | `DELETE` | `/v1/auth/api-keys/{key_id}` |

---

## Rate Limits

Rate limits are enforced per API key based on your tier:

| Tier | Requests/min | Trades/min | Use Case |
|------|-------------|-----------|----------|
| **Free** | 60 | 5 | Testing & evaluation |
| **Builder** | 300 | 30 | Production applications |
| **Pro** | 1,000 | 100 | High-frequency trading |
| **Feed** | 3,000 | 0 | Data feed only (no trading) |

### Rate Limit Headers

Every response includes rate limit information:

```
X-RateLimit-Limit: 300
X-RateLimit-Remaining: 287
X-RateLimit-Reset: 42
```

When rate limited, you'll receive a `429 Too Many Requests` response.

---

## Supported Platforms

| Platform | Slug | Chain | Collateral | Description |
|----------|------|-------|------------|-------------|
| **Kalshi** | `kalshi` | Solana | USDC | CFTC-regulated prediction market |
| **Polymarket** | `polymarket` | Polygon | USDC | World's largest prediction market |
| **Myriad** | `myriad` | Abstract | USDC.e | Multi-chain prediction protocol |
| **Opinion Labs** | `opinion` | BSC | USDT | AI-oracle powered market |
| **Limitless** | `limitless` | Base | USDC | L2-native exchange |

---

## Endpoints

### Platforms

#### List Platforms

```
GET /v1/platforms
```

Returns all supported prediction market platforms.

**Response:**
```json
[
  {
    "name": "Kalshi",
    "slug": "kalshi",
    "chain": "solana",
    "collateral": "USDC",
    "description": "CFTC-regulated prediction market on Solana via DFlow"
  },
  ...
]
```

---

### Markets

#### List Markets

```
GET /v1/markets
```

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `platform` | string | all | Filter by platform slug |
| `search` | string | — | Search markets by title |
| `category` | string | — | Filter by category |
| `active` | boolean | `true` | Show only active markets |
| `limit` | integer | 20 | Max results (1-100) |
| `offset` | integer | 0 | Pagination offset |

**Example:**
```bash
curl "https://api.spreddterminal.com/v1/markets?platform=polymarket&search=bitcoin&limit=5" \
  -H "X-API-Key: YOUR_KEY"
```

**Response:**
```json
[
  {
    "platform": "polymarket",
    "market_id": "0x1234...",
    "title": "Will Bitcoin reach $100K by March 2026?",
    "description": "This market resolves Yes if...",
    "category": "Crypto",
    "yes_price": 0.72,
    "no_price": 0.28,
    "volume": 1250000.0,
    "liquidity": 450000.0,
    "end_date": "2026-03-31T23:59:59Z",
    "is_active": true,
    "chain": "polygon",
    "collateral_token": "USDC",
    "outcomes": ["Yes", "No"],
    "url": "https://polymarket.com/event/..."
  }
]
```

#### Get Market Detail

```
GET /v1/markets/{platform}/{market_id}
```

Returns detailed information for a single market.

**Example:**
```bash
curl "https://api.spreddterminal.com/v1/markets/polymarket/0x1234..." \
  -H "X-API-Key: YOUR_KEY"
```

#### Get Order Book

```
GET /v1/markets/{platform}/{market_id}/orderbook
```

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `outcome` | string | `yes` | `yes` or `no` |

**Response:**
```json
{
  "platform": "polymarket",
  "market_id": "0x1234...",
  "bids": [
    {"price": 0.71, "size": 5000.0},
    {"price": 0.70, "size": 12000.0}
  ],
  "asks": [
    {"price": 0.73, "size": 3500.0},
    {"price": 0.74, "size": 8000.0}
  ],
  "spread": 0.02
}
```

---

### Trading

The trading flow has three steps:

1. **Quote** — Get current pricing without committing
2. **Prepare** — Get unsigned transactions for client-side signing
3. **Execute** — Sign and broadcast with a private key (key used in-memory only)

#### Get Quote

```
POST /v1/trading/quote
```

```json
{
  "platform": "polymarket",
  "market_id": "0x1234...",
  "outcome": "yes",
  "side": "buy",
  "amount": 100.0
}
```

**Response:**
```json
{
  "platform": "polymarket",
  "market_id": "0x1234...",
  "outcome": "yes",
  "side": "buy",
  "input_amount": 100.0,
  "expected_output": 138.89,
  "price_per_token": 0.72,
  "price_impact": 0.001,
  "fee_amount": 0.5,
  "fee_bps": 50,
  "expires_at": "2026-02-28T12:05:00Z",
  "quote_data": {"...": "opaque data for prepare/execute"}
}
```

#### Prepare Transaction

```
POST /v1/trading/prepare
```

Returns unsigned transaction(s) that you can sign client-side.

```json
{
  "platform": "polymarket",
  "market_id": "0x1234...",
  "outcome": "yes",
  "side": "buy",
  "amount": 100.0,
  "wallet_address": "0xYourWalletAddress"
}
```

**Response:**
```json
{
  "transactions": [
    {
      "to": "0xContractAddress",
      "data": "0xcalldata...",
      "value": "0",
      "gas": "250000",
      "chain_id": 137,
      "description": "Approve USDC spending"
    },
    {
      "to": "0xContractAddress",
      "data": "0xcalldata...",
      "value": "0",
      "gas": "350000",
      "chain_id": 137,
      "description": "Place buy order"
    }
  ],
  "quote": {
    "...": "same as quote response"
  }
}
```

#### Execute Trade

```
POST /v1/trading/execute
```

Signs and broadcasts the trade. The private key is used in-memory only and **never stored**.

```json
{
  "platform": "polymarket",
  "market_id": "0x1234...",
  "outcome": "yes",
  "side": "buy",
  "amount": 100.0,
  "wallet_address": "0xYourWalletAddress",
  "private_key": "0xYourPrivateKey"
}
```

**Response:**
```json
{
  "tx_hash": "0xabc123...",
  "status": "confirmed",
  "platform": "polymarket",
  "market_id": "0x1234...",
  "input_amount": 100.0,
  "output_amount": 138.89,
  "fee_amount": 0.5,
  "explorer_url": "https://polygonscan.com/tx/0xabc123..."
}
```

> **Security Note:** Private keys are used solely to sign the transaction in-memory and are immediately discarded. They are never logged, stored, or transmitted. For maximum security, use the **Prepare** flow and sign transactions client-side.

---

### Positions

#### List Positions

```
GET /v1/positions
```

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `wallet_address` | string | — | Filter by wallet |
| `platform` | string | — | Filter by platform |
| `status` | string | `open` | `open` or `closed` |
| `limit` | integer | 50 | Max results (1-200) |
| `offset` | integer | 0 | Pagination offset |

**Response:**
```json
[
  {
    "id": "position-uuid",
    "wallet_address": "0xYourWallet",
    "platform": "polymarket",
    "market_id": "0x1234...",
    "outcome": "yes",
    "token_amount": "138.89",
    "avg_entry_price": 0.72,
    "current_price": 0.78,
    "status": "open",
    "created_at": "2026-02-28T12:00:00Z",
    "updated_at": "2026-02-28T14:30:00Z"
  }
]
```

---

### Arbitrage

#### Find Opportunities

```
GET /v1/arbitrage
```

Finds cross-platform spread opportunities by matching similar markets across all platforms.

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `min_spread` | float | 0.02 | Minimum spread (0-1 scale) |
| `limit` | integer | 20 | Max results (1-50) |

**Response:**
```json
[
  {
    "market_title": "Will Bitcoin reach $100K by March 2026?",
    "outcome": "YES",
    "buy_platform": "limitless",
    "buy_price": 0.68,
    "sell_platform": "polymarket",
    "sell_price": 0.73,
    "spread": 0.05,
    "spread_pct": 7.09
  }
]
```

---

### Usage

#### Get Usage Stats

```
GET /v1/usage
```

Returns current billing period usage for your account.

**Response:**
```json
{
  "account_id": "your-account-uuid",
  "api_key_prefix": "sprdd_pk_a1b2c3",
  "tier": "builder",
  "rate_limit_rpm": 300,
  "rate_limit_tpm": 30,
  "period_start": "2026-02-01",
  "period_end": "2026-02-28",
  "total_requests": 15420,
  "total_trades": 87,
  "total_volume": "42350.00",
  "total_fees": "211.75"
}
```

---

### Feed (Real-Time Market Data)

The Feed API provides a canonical market data layer optimized for real-time applications, data pipelines, and Bittensor subnet validators.

#### List Feed Markets

```
GET /v1/feed/markets
```

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `platform` | string | all | Filter by platform |
| `search` | string | — | Search by title |
| `category` | string | — | Filter by category |
| `active` | boolean | — | Filter by active status |
| `limit` | integer | 100 | Max results (1-2000) |
| `offset` | integer | 0 | Pagination offset |

**Response:**
```json
{
  "data_timestamp": 1709136000000,
  "data": [
    {
      "market_id": "0x1234...",
      "platform": "polymarket",
      "title": "Will Bitcoin reach $100K?",
      "outcomes": {"Yes": 0.72, "No": 0.28},
      "volume_24h": 125000.0,
      "liquidity": 45000.0,
      "last_updated": 1709136000000
    }
  ]
}
```

#### Get Market Odds

```
GET /v1/feed/markets/{platform}/{market_id}
```

#### Get Feed Order Book

```
GET /v1/feed/markets/{platform}/{market_id}/orderbook?outcome=yes
```

#### Get Market Metadata

```
GET /v1/feed/markets/{platform}/{market_id}/metadata
```

**Response:**
```json
{
  "data_timestamp": 1709136000000,
  "data": {
    "market_id": "0x1234...",
    "platform": "polymarket",
    "title": "Will Bitcoin reach $100K?",
    "description": "This market resolves Yes if...",
    "category": "Crypto",
    "resolution_source": "CoinGecko",
    "end_date": "2026-03-31T23:59:59Z",
    "created_date": "2026-01-15T00:00:00Z",
    "status": "active",
    "resolution_outcome": null,
    "volume_total": 2500000.0
  }
}
```

#### Get Resolution Status

```
GET /v1/feed/markets/{platform}/{market_id}/resolution
```

**Response:**
```json
{
  "data_timestamp": 1709136000000,
  "data": {
    "market_id": "0x1234...",
    "platform": "polymarket",
    "is_resolved": false,
    "winning_outcome": null,
    "resolution_timestamp": null
  }
}
```

#### Platform Health Status

```
GET /v1/feed/platforms/status
```

Returns health status for all feed platforms.

#### Sync All Markets

```
GET /v1/feed/sync
```

Forces a fresh fetch of all markets from all platforms. Includes the canary market for staleness detection.

---

### WebSocket — Real-Time Feed

```
wss://api.spreddterminal.com/v1/feed/ws?api_key=YOUR_KEY
```

Connects to the real-time market snapshot stream. Broadcasts every 5 seconds.

#### Connection

```javascript
const ws = new WebSocket(
  'wss://api.spreddterminal.com/v1/feed/ws?api_key=sprdd_pk_...'
);

ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  console.log('Snapshot:', data.data_timestamp, data.markets.length, 'markets');
};

// Keep alive
setInterval(() => ws.send('ping'), 30000);
```

#### Message Format

```json
{
  "type": "market_snapshot",
  "data_timestamp": 1709136000000,
  "markets": [
    {
      "market_id": "0x1234...",
      "platform": "polymarket",
      "title": "...",
      "outcomes": {"Yes": 0.72, "No": 0.28},
      "volume_24h": 125000.0,
      "liquidity": 45000.0,
      "last_updated": 1709136000000
    }
  ],
  "canary": {
    "market_id": "canary-staleness-check",
    "platform": "canary",
    "title": "Canary Staleness Check",
    "outcomes": {"Yes": 0.42, "No": 0.58},
    "expected_price": 0.42,
    "injected_at": 1709136000000
  }
}
```

#### Canary Market

The `canary` object is a synthetic market injected every 60 seconds with random prices. Use it to detect feed staleness — if the `injected_at` timestamp is more than 2 minutes old, the feed may be stale.

---

### Health Check

```
GET /health
```

No authentication required.

**Response:**
```json
{
  "status": "ok",
  "database": "connected",
  "redis": "healthy",
  "platforms_registered": 5,
  "cache_stats": {
    "hits": 1234,
    "misses": 56,
    "hit_rate": 95.7,
    "total": 1290
  }
}
```

---

## Error Handling

All errors follow a consistent format:

```json
{
  "detail": "Human-readable error message"
}
```

### HTTP Status Codes

| Code | Meaning |
|------|---------|
| `200` | Success |
| `400` | Bad request (invalid parameters, failed quote) |
| `401` | Invalid or revoked API key |
| `403` | Account deactivated |
| `404` | Resource not found (platform, market) |
| `409` | Conflict (duplicate email) |
| `429` | Rate limit exceeded |
| `500` | Trade execution failed / server error |

### Common Error Scenarios

**Invalid API key:**
```json
{"detail": "Invalid or revoked API key"}
```

**Rate limited:**
```json
{"detail": "Rate limit exceeded"}
```
Headers: `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset`

**Market not found:**
```json
{"detail": "Market '0xinvalid' not found on polymarket"}
```

**Platform unavailable:**
```json
{"detail": "Platform 'kalshi' not found"}
```

---

## Fees

A 0.5% (50 basis points) platform fee applies to all trades.

| Platform | Fee Mechanism |
|----------|--------------|
| **Kalshi** | `feeAccount` + `platformFeeScale` in order params |
| **Polymarket** | Builder API key revenue share |
| **Myriad** | Referral code in quote request |
| **Opinion** | Post-trade transfer |
| **Limitless** | Post-trade transfer |

Fee amount is included in every quote and execute response.

---

## Code Examples

### Python

```python
import httpx

BASE_URL = "https://api.spreddterminal.com"
API_KEY = "sprdd_pk_your_key_here"
HEADERS = {"X-API-Key": API_KEY}

client = httpx.Client(base_url=BASE_URL, headers=HEADERS)

# List markets
markets = client.get("/v1/markets", params={"platform": "polymarket", "limit": 10}).json()

# Get a quote
quote = client.post("/v1/trading/quote", json={
    "platform": "polymarket",
    "market_id": markets[0]["market_id"],
    "outcome": "yes",
    "side": "buy",
    "amount": 50.0,
}).json()

print(f"Price: {quote['price_per_token']} | Output: {quote['expected_output']} tokens")
```

### JavaScript / TypeScript

```typescript
const BASE_URL = 'https://api.spreddterminal.com';
const API_KEY = 'sprdd_pk_your_key_here';

async function getMarkets(platform: string) {
  const res = await fetch(`${BASE_URL}/v1/markets?platform=${platform}&limit=10`, {
    headers: { 'X-API-Key': API_KEY },
  });
  return res.json();
}

async function getQuote(platform: string, marketId: string, outcome: string, amount: number) {
  const res = await fetch(`${BASE_URL}/v1/trading/quote`, {
    method: 'POST',
    headers: {
      'X-API-Key': API_KEY,
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      platform,
      market_id: marketId,
      outcome,
      side: 'buy',
      amount,
    }),
  });
  return res.json();
}

// Usage
const markets = await getMarkets('polymarket');
const quote = await getQuote('polymarket', markets[0].market_id, 'yes', 100);
console.log(`Price: ${quote.price_per_token}`);
```

### cURL

```bash
# Sign up
curl -X POST https://api.spreddterminal.com/v1/auth/signup \
  -H "Content-Type: application/json" \
  -d '{"email": "dev@example.com"}'

# Generate API key
curl -X POST https://api.spreddterminal.com/v1/auth/api-keys \
  -H "Content-Type: application/json" \
  -d '{"account_id": "YOUR_ACCOUNT_ID", "tier": "builder"}'

# List markets
curl "https://api.spreddterminal.com/v1/markets?platform=polymarket" \
  -H "X-API-Key: YOUR_KEY"

# Get quote
curl -X POST https://api.spreddterminal.com/v1/trading/quote \
  -H "X-API-Key: YOUR_KEY" \
  -H "Content-Type: application/json" \
  -d '{"platform":"polymarket","market_id":"0x...","outcome":"yes","side":"buy","amount":100}'

# Find arbitrage
curl "https://api.spreddterminal.com/v1/arbitrage?min_spread=0.03" \
  -H "X-API-Key: YOUR_KEY"

# WebSocket feed
wscat -c "wss://api.spreddterminal.com/v1/feed/ws?api_key=YOUR_KEY"
```

---

## Changelog

### v1.0.0 (2026-02-28)
- Initial public release
- 5 prediction market platforms: Kalshi, Polymarket, Myriad, Opinion Labs, Limitless
- Full trading flow: quote, prepare, execute
- Real-time WebSocket feed with canary market
- Cross-platform arbitrage detection
- API key authentication with tiered rate limits
- Redis-backed caching for high performance
- Position tracking with cost-basis averaging
