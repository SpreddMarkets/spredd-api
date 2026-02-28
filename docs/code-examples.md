# Code Examples

Complete working examples for common use cases.

## Python — Market Scanner

Scans all platforms for markets matching a keyword and displays current odds.

```python
import httpx

BASE = "https://api.spreddterminal.com"
KEY = "sprdd_pk_..."

client = httpx.Client(base_url=BASE, headers={"X-API-Key": KEY}, timeout=30)


def scan_markets(query: str, limit: int = 20):
    """Search markets across all platforms."""
    resp = client.get("/v1/markets", params={"search": query, "limit": limit})
    resp.raise_for_status()
    markets = resp.json()

    for m in markets:
        yes = m.get("yes_price", 0) or 0
        print(f"[{m['platform']:12}] {m['title'][:60]:60} YES: {yes:.2f}")

    return markets


def get_orderbook(platform: str, market_id: str, outcome: str = "yes"):
    """Get order book for a market."""
    resp = client.get(f"/v1/markets/{platform}/{market_id}/orderbook", params={"outcome": outcome})
    resp.raise_for_status()
    return resp.json()


if __name__ == "__main__":
    markets = scan_markets("bitcoin")
    if markets:
        ob = get_orderbook(markets[0]["platform"], markets[0]["market_id"])
        print(f"\nTop bid: {ob['bids'][0] if ob['bids'] else 'none'}")
        print(f"Top ask: {ob['asks'][0] if ob['asks'] else 'none'}")
```

## Python — Arbitrage Bot

Finds and displays cross-platform arbitrage opportunities.

```python
import httpx
import time

BASE = "https://api.spreddterminal.com"
KEY = "sprdd_pk_..."

client = httpx.Client(base_url=BASE, headers={"X-API-Key": KEY}, timeout=30)


def find_arbitrage(min_spread: float = 0.03):
    resp = client.get("/v1/arbitrage", params={"min_spread": min_spread, "limit": 20})
    resp.raise_for_status()
    return resp.json()


def monitor_arbitrage(interval: int = 60, min_spread: float = 0.03):
    """Continuously monitor for arbitrage opportunities."""
    print(f"Monitoring for arbitrage (min spread: {min_spread * 100}%)...\n")

    while True:
        opportunities = find_arbitrage(min_spread)

        if opportunities:
            print(f"[{time.strftime('%H:%M:%S')}] Found {len(opportunities)} opportunities:")
            for opp in opportunities:
                print(
                    f"  {opp['market_title'][:50]:50} "
                    f"BUY on {opp['buy_platform']:12} @ {opp['buy_price']:.3f} | "
                    f"SELL on {opp['sell_platform']:12} @ {opp['sell_price']:.3f} | "
                    f"Spread: {opp['spread_pct']:.1f}%"
                )
        else:
            print(f"[{time.strftime('%H:%M:%S')}] No opportunities above {min_spread * 100}%")

        time.sleep(interval)


if __name__ == "__main__":
    monitor_arbitrage(interval=30, min_spread=0.02)
```

## Python — Trade Execution

Complete trade flow with quote and execute.

```python
import httpx

BASE = "https://api.spreddterminal.com"
KEY = "sprdd_pk_..."

client = httpx.Client(base_url=BASE, headers={"X-API-Key": KEY}, timeout=30)


def get_quote(platform: str, market_id: str, outcome: str, side: str, amount: float):
    resp = client.post("/v1/trading/quote", json={
        "platform": platform,
        "market_id": market_id,
        "outcome": outcome,
        "side": side,
        "amount": amount,
    })
    resp.raise_for_status()
    return resp.json()


def execute_trade(platform: str, market_id: str, outcome: str, side: str,
                  amount: float, wallet: str, private_key: str):
    resp = client.post("/v1/trading/execute", json={
        "platform": platform,
        "market_id": market_id,
        "outcome": outcome,
        "side": side,
        "amount": amount,
        "wallet_address": wallet,
        "private_key": private_key,
    })
    resp.raise_for_status()
    return resp.json()


if __name__ == "__main__":
    # 1. Get quote
    quote = get_quote("polymarket", "0xMARKET_ID", "yes", "buy", 50.0)
    print(f"Quote: {quote['expected_output']} tokens @ {quote['price_per_token']}")
    print(f"Fee: {quote['fee_amount']} ({quote['fee_bps']} bps)")

    # 2. Execute (uncomment to trade)
    # result = execute_trade(
    #     "polymarket", "0xMARKET_ID", "yes", "buy", 50.0,
    #     "0xYOUR_WALLET", "0xYOUR_PRIVATE_KEY"
    # )
    # print(f"TX: {result['explorer_url']}")
```

## JavaScript — Real-Time Dashboard

WebSocket-based real-time market dashboard.

```javascript
const API_KEY = 'sprdd_pk_...';
const BASE_URL = 'https://api.spreddterminal.com';

// REST helper
async function api(path, options = {}) {
  const res = await fetch(`${BASE_URL}${path}`, {
    ...options,
    headers: { 'X-API-Key': API_KEY, 'Content-Type': 'application/json', ...options.headers },
  });
  if (!res.ok) throw new Error(`API error: ${res.status} ${await res.text()}`);
  return res.json();
}

// Get platforms
async function listPlatforms() {
  return api('/v1/platforms');
}

// Search markets
async function searchMarkets(query, limit = 10) {
  return api(`/v1/markets?search=${encodeURIComponent(query)}&limit=${limit}`);
}

// Get quote
async function getQuote(platform, marketId, outcome, side, amount) {
  return api('/v1/trading/quote', {
    method: 'POST',
    body: JSON.stringify({ platform, market_id: marketId, outcome, side, amount }),
  });
}

// WebSocket feed
function connectFeed(onSnapshot) {
  const ws = new WebSocket(`wss://api.spreddterminal.com/v1/feed/ws?api_key=${API_KEY}`);

  ws.onmessage = (e) => {
    const data = JSON.parse(e.data);
    onSnapshot(data);
  };

  ws.onclose = () => setTimeout(() => connectFeed(onSnapshot), 5000);

  // Keep alive
  setInterval(() => {
    if (ws.readyState === WebSocket.OPEN) ws.send('ping');
  }, 30000);

  return ws;
}

// Usage
connectFeed((snapshot) => {
  const { markets, canary } = snapshot;
  console.clear();
  console.log(`Feed: ${markets.length} markets | Canary age: ${Date.now() - canary.injected_at}ms`);
  markets.slice(0, 10).forEach(m => {
    console.log(`  ${m.platform.padEnd(12)} ${m.title.slice(0, 50).padEnd(50)} YES: ${m.outcomes.Yes?.toFixed(2)}`);
  });
});
```

## TypeScript — Position Tracker

Track your positions and calculate P&L.

```typescript
const BASE_URL = 'https://api.spreddterminal.com';
const API_KEY = 'sprdd_pk_...';

interface Position {
  id: string;
  wallet_address: string;
  platform: string;
  market_id: string;
  outcome: string;
  token_amount: string;
  avg_entry_price: number;
  current_price: number | null;
  status: string;
}

async function getPositions(walletAddress?: string): Promise<Position[]> {
  const params = new URLSearchParams({ status: 'open' });
  if (walletAddress) params.set('wallet_address', walletAddress);

  const res = await fetch(`${BASE_URL}/v1/positions?${params}`, {
    headers: { 'X-API-Key': API_KEY },
  });
  return res.json();
}

async function displayPnL() {
  const positions = await getPositions();

  let totalPnL = 0;
  console.log('Open Positions:\n');

  for (const pos of positions) {
    const tokens = parseFloat(pos.token_amount);
    const entry = pos.avg_entry_price;
    const current = pos.current_price ?? entry;
    const pnl = (current - entry) * tokens;
    const pnlPct = ((current - entry) / entry * 100);
    totalPnL += pnl;

    console.log(
      `${pos.platform.padEnd(12)} ${pos.outcome.toUpperCase().padEnd(4)} ` +
      `${tokens.toFixed(2).padStart(10)} tokens | ` +
      `Entry: ${entry.toFixed(3)} | Current: ${current.toFixed(3)} | ` +
      `PnL: ${pnl >= 0 ? '+' : ''}${pnl.toFixed(2)} (${pnlPct >= 0 ? '+' : ''}${pnlPct.toFixed(1)}%)`
    );
  }

  console.log(`\nTotal PnL: ${totalPnL >= 0 ? '+' : ''}$${totalPnL.toFixed(2)}`);
}

displayPnL();
```

## cURL — Complete Workflow

```bash
#!/bin/bash
API="https://api.spreddterminal.com"
KEY="sprdd_pk_..."

# 1. List platforms
echo "=== Platforms ==="
curl -s "$API/v1/platforms" -H "X-API-Key: $KEY" | jq '.[].slug'

# 2. Search markets
echo -e "\n=== Bitcoin Markets ==="
curl -s "$API/v1/markets?search=bitcoin&limit=3" -H "X-API-Key: $KEY" | \
  jq '.[] | "\(.platform) | \(.title) | YES: \(.yes_price)"'

# 3. Get quote
echo -e "\n=== Quote ==="
curl -s -X POST "$API/v1/trading/quote" \
  -H "X-API-Key: $KEY" \
  -H "Content-Type: application/json" \
  -d '{"platform":"polymarket","market_id":"MARKET_ID","outcome":"yes","side":"buy","amount":100}' | jq .

# 4. Check positions
echo -e "\n=== Positions ==="
curl -s "$API/v1/positions?status=open" -H "X-API-Key: $KEY" | jq .

# 5. Find arbitrage
echo -e "\n=== Arbitrage ==="
curl -s "$API/v1/arbitrage?min_spread=0.02" -H "X-API-Key: $KEY" | \
  jq '.[] | "\(.market_title) | \(.buy_platform) @ \(.buy_price) → \(.sell_platform) @ \(.sell_price) | Spread: \(.spread_pct)%"'

# 6. Check usage
echo -e "\n=== Usage ==="
curl -s "$API/v1/usage" -H "X-API-Key: $KEY" | jq .
```
