# Rate Limits & Tiers

Rate limits protect the API and ensure fair usage for all users.

## Tiers

| Tier | Requests/min (RPM) | Trades/min (TPM) | Best For |
|------|-------------------|-------------------|----------|
| **Free** | 60 | 5 | Testing, evaluation, hobby projects |
| **Builder** | 300 | 30 | Production applications, bots |
| **Pro** | 1,000 | 100 | High-frequency trading, institutional |
| **Feed** | 3,000 | 0 | Data pipelines, analytics (no trading) |

## How Rate Limits Work

- **RPM (Requests Per Minute)** — Applied to all endpoints. Counts every API call.
- **TPM (Trades Per Minute)** — Applied to trading endpoints only (`/v1/trading/quote`, `/v1/trading/prepare`, `/v1/trading/execute`). The Feed tier has 0 TPM — it cannot trade.

Rate limits use a **sliding window** algorithm. If Redis is connected, limits are distributed across all API instances. Otherwise, limits are tracked per-instance in memory.

## Rate Limit Headers

Every response includes these headers:

```
X-RateLimit-Limit: 300        # Your tier's limit
X-RateLimit-Remaining: 287    # Requests remaining in window
X-RateLimit-Reset: 42         # Seconds until window resets
```

## When You're Rate Limited

You'll receive a `429 Too Many Requests` response:

```json
{"detail": "Rate limit exceeded"}
```

**What to do:**
1. Read `X-RateLimit-Reset` header
2. Wait that many seconds
3. Retry your request

## Tips for Staying Under Limits

1. **Cache responses client-side** — Markets data doesn't change every second
2. **Use the WebSocket feed** — For real-time data, use `wss://` instead of polling REST endpoints
3. **Batch your logic** — Get all markets in one call instead of individual lookups
4. **Use the Feed tier** — If you only need data, the Feed tier gives 3,000 RPM
5. **Monitor with /v1/usage** — Track your consumption across the billing period

## Changing Tiers

To upgrade or change your tier, create a new API key with the desired tier:

```bash
curl -X POST https://api.spreddterminal.com/v1/auth/api-keys \
  -H "Content-Type: application/json" \
  -d '{"account_id": "YOUR_ID", "tier": "pro", "label": "upgraded-key"}'
```

Then update your application to use the new key and revoke the old one.
