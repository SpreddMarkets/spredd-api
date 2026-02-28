# Authentication

All API requests (except signup and health check) require an API key.

## API Key Format

```
sprdd_pk_{64_hex_characters}
```

Total length: 73 characters. Keys are hashed with SHA-256 before storage — Spredd never stores your raw API key.

## Using Your Key

Include the key in the `X-API-Key` header:

```bash
curl https://api.spreddterminal.com/v1/platforms \
  -H "X-API-Key: sprdd_pk_a1b2c3d4e5f6..."
```

## Creating an Account

```
POST /v1/auth/signup
```

```json
{
  "email": "you@company.com",
  "company_name": "Your Company"   // optional
}
```

Returns your `account_id` which you need to generate API keys.

## Generating API Keys

```
POST /v1/auth/api-keys
```

```json
{
  "account_id": "your-account-uuid",
  "label": "production-bot",       // optional, for your reference
  "tier": "builder"                // free, builder, pro, or feed
}
```

The response contains your full API key. **Save it immediately — it cannot be retrieved again.**

```json
{
  "id": "key-uuid",
  "api_key": "sprdd_pk_a1b2c3d4e5f6...",
  "key_prefix": "sprdd_pk_a1b2c3",
  "label": "production-bot",
  "tier": "builder",
  "rate_limit_rpm": 300,
  "rate_limit_tpm": 30,
  "created_at": "2026-02-28T12:00:00Z"
}
```

## Listing Your Keys

```
GET /v1/auth/api-keys?account_id=your-account-uuid
```

Returns key metadata (prefix, tier, status, last used). Does **not** return full keys.

## Revoking a Key

```
DELETE /v1/auth/api-keys/{key_id}
```

Immediately deactivates the key. All requests using this key will return 401.

## Key Security Best Practices

1. **Never commit keys to version control** — use environment variables
2. **Use separate keys for dev/prod** — label them accordingly
3. **Rotate keys periodically** — create new key, update your app, revoke old key
4. **Use the minimum tier needed** — lower tiers limit blast radius if compromised
5. **Monitor usage** — check `GET /v1/usage` for unexpected activity
