# Spredd Terminal API

**The unified prediction market trading API.**

Spredd Terminal gives you a single API to access market data, quotes, and trade execution across all major prediction market platforms.

## What You Can Build

- **Trading bots** — Automate prediction market strategies across 5 platforms
- **Data dashboards** — Real-time odds, orderbooks, and market analytics
- **Arbitrage engines** — Detect and act on cross-platform price discrepancies
- **Research tools** — Historical data, market resolution tracking
- **Portfolio trackers** — Position management with cost-basis averaging

## Supported Platforms

| Platform | Chain | Collateral | Type |
|----------|-------|------------|------|
| **Kalshi** | Solana | USDC | CFTC-regulated |
| **Polymarket** | Polygon | USDC | CLOB-based |
| **Myriad** | Abstract | USDC.e | Multi-chain |
| **Opinion Labs** | BSC | USDT | AI-oracle |
| **Limitless** | Base | USDC | L2-native |

## Key Features

- **Unified API** — One interface for all platforms
- **Three trading modes** — Quote, Prepare (unsigned tx), Execute (server-side signing)
- **Real-time WebSocket** — Live market snapshots every 5 seconds
- **Cross-platform arbitrage** — Built-in spread detection
- **Tiered rate limits** — From 60 RPM (Free) to 3,000 RPM (Feed)
- **0.5% trading fee** — Transparent, included in every quote

## Base URL

```
https://api.spreddterminal.com
```

## Quick Links

- [Quick Start Guide](quickstart.md) — Get trading in 5 minutes
- [API Reference](api-reference.md) — Complete endpoint documentation
- [Trading Guide](trading-guide.md) — Step-by-step trading flow
- [WebSocket Feed](websocket-feed.md) — Real-time data streaming
