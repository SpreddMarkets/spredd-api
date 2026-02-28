# Error Handling

All API errors return a consistent JSON format with an HTTP status code and detail message.

## Error Format

```json
{
  "detail": "Human-readable error description"
}
```

## HTTP Status Codes

| Code | Name | Description |
|------|------|-------------|
| `200` | OK | Request succeeded |
| `400` | Bad Request | Invalid parameters, failed quote, or bad private key |
| `401` | Unauthorized | Missing, invalid, or revoked API key |
| `403` | Forbidden | Account is deactivated |
| `404` | Not Found | Platform, market, or resource not found |
| `409` | Conflict | Duplicate resource (e.g., email already registered) |
| `429` | Too Many Requests | Rate limit exceeded |
| `500` | Internal Server Error | Trade execution failed or unexpected error |

## Common Errors

### Authentication

```json
// Missing X-API-Key header
{"detail": "Invalid or revoked API key"}

// Revoked key
{"detail": "Invalid or revoked API key"}

// Deactivated account
{"detail": "Account is deactivated"}
```

### Rate Limiting

```json
{"detail": "Rate limit exceeded"}
{"detail": "Request rate limit exceeded"}
{"detail": "Trade rate limit exceeded"}
```

Rate limit responses include headers:
```
X-RateLimit-Limit: 300
X-RateLimit-Remaining: 0
X-RateLimit-Reset: 42
```

`X-RateLimit-Reset` is seconds until the limit resets.

### Markets

```json
{"detail": "Platform 'invalid' not found"}
{"detail": "Market '0xinvalid' not found on polymarket"}
{"detail": "Platform 'invalid' not found. Valid: ['polymarket', 'kalshi', 'limitless', 'opinion']"}
```

### Trading

```json
// Bad parameters
{"detail": "Invalid outcome: maybe. Must be 'yes' or 'no'"}

// Quote failure
{"detail": "Insufficient liquidity for this trade size"}

// Private key error
{"detail": "Invalid private key: Expecting 32 bytes"}

// Execution failure
{"detail": "Trade execution failed"}
```

### Account

```json
{"detail": "Email already registered"}
{"detail": "Account not found"}
{"detail": "API key not found"}
{"detail": "Invalid tier: ultra. Must be free, builder, pro, or feed"}
```

## Retry Strategy

| Error Code | Retry? | Strategy |
|-----------|--------|----------|
| `400` | No | Fix request parameters |
| `401` | No | Check/regenerate API key |
| `403` | No | Contact support |
| `404` | No | Verify platform/market ID |
| `409` | No | Use existing resource |
| `429` | Yes | Wait for `X-RateLimit-Reset` seconds |
| `500` | Yes | Exponential backoff (1s, 2s, 4s, max 30s) |

### Example Retry Logic (Python)

```python
import httpx
import time

def api_request(method, url, **kwargs):
    max_retries = 3
    for attempt in range(max_retries):
        response = httpx.request(method, url, **kwargs)

        if response.status_code == 429:
            reset = int(response.headers.get("X-RateLimit-Reset", "60"))
            time.sleep(reset)
            continue

        if response.status_code >= 500:
            time.sleep(2 ** attempt)
            continue

        return response

    raise Exception(f"Failed after {max_retries} retries")
```
