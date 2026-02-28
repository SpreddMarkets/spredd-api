# WebSocket Feed

The WebSocket feed provides real-time market snapshots across all platforms.

## Connection

```
wss://api.spreddterminal.com/v1/feed/ws?api_key=YOUR_KEY
```

Authentication is via the `api_key` query parameter. Invalid or revoked keys are rejected with close code `4001`.

## Message Types

### Market Snapshot (Server → Client)

Broadcast every 5 seconds with all current market data:

```json
{
  "type": "market_snapshot",
  "data_timestamp": 1709136000000,
  "markets": [
    {
      "market_id": "0x1234...",
      "platform": "polymarket",
      "title": "Will Bitcoin reach $100K?",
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

### Ping/Pong (Client → Server → Client)

Send `ping` to keep the connection alive:

```
Client: ping
Server: pong
```

## Canary Market

Every snapshot includes a `canary` market — a synthetic market with random prices that rotates every 60 seconds. Use it to detect feed staleness:

```javascript
const MAX_CANARY_AGE_MS = 120_000; // 2 minutes

ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  const canaryAge = Date.now() - data.canary.injected_at;

  if (canaryAge > MAX_CANARY_AGE_MS) {
    console.warn('Feed may be stale!', canaryAge, 'ms old');
  }
};
```

## JavaScript Example

```javascript
const API_KEY = 'sprdd_pk_...';

function connectFeed() {
  const ws = new WebSocket(
    `wss://api.spreddterminal.com/v1/feed/ws?api_key=${API_KEY}`
  );

  ws.onopen = () => {
    console.log('Connected to Spredd feed');
  };

  ws.onmessage = (event) => {
    const snapshot = JSON.parse(event.data);
    const { markets, canary, data_timestamp } = snapshot;

    console.log(`[${new Date(data_timestamp).toISOString()}] ${markets.length} markets`);

    // Process markets
    for (const market of markets) {
      console.log(`${market.platform} | ${market.title} | YES: ${market.outcomes.Yes}`);
    }
  };

  ws.onclose = (event) => {
    console.log('Disconnected:', event.code, event.reason);
    // Reconnect after 5 seconds
    setTimeout(connectFeed, 5000);
  };

  ws.onerror = (error) => {
    console.error('WebSocket error:', error);
  };

  // Keep alive every 30 seconds
  const pingInterval = setInterval(() => {
    if (ws.readyState === WebSocket.OPEN) {
      ws.send('ping');
    } else {
      clearInterval(pingInterval);
    }
  }, 30000);

  return ws;
}

connectFeed();
```

## Python Example

```python
import asyncio
import json
import websockets

API_KEY = "sprdd_pk_..."

async def connect_feed():
    uri = f"wss://api.spreddterminal.com/v1/feed/ws?api_key={API_KEY}"

    async for ws in websockets.connect(uri):
        try:
            async for message in ws:
                snapshot = json.loads(message)
                markets = snapshot["markets"]
                canary = snapshot["canary"]
                print(f"Received {len(markets)} markets, canary age: {canary['injected_at']}")
        except websockets.ConnectionClosed:
            print("Disconnected, reconnecting...")
            continue

asyncio.run(connect_feed())
```

## Configuration

| Setting | Default | Description |
|---------|---------|-------------|
| Broadcast interval | 5 seconds | How often snapshots are sent |
| Canary rotation | 60 seconds | How often canary prices change |
| Platforms included | polymarket, kalshi, limitless, opinion | Which platforms are in the feed |

## Error Codes

| Close Code | Reason |
|-----------|--------|
| `4001` | Invalid or revoked API key |
| `1000` | Normal close |
| `1006` | Abnormal close (network error) |
