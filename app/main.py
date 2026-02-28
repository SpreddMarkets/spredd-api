import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.platforms.registry import platform_registry
from app.routes.feed_ws import broadcast_loop
from app.services.cache import cache
from app.services.canary import canary_generator

logging.basicConfig(level=getattr(logging, settings.log_level.upper(), logging.INFO))
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Connect Redis cache
    await cache.connect()

    # Initialize all platform adapters
    await platform_registry.initialize_all()

    # Initialize canary with configured interval
    canary_generator._interval = settings.feed_canary_interval_seconds
    canary_generator.generate()

    # Start WebSocket broadcast loop
    task = asyncio.create_task(broadcast_loop(interval=settings.feed_ws_interval_seconds))

    logger.info("Spredd Terminal API started")
    yield

    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass
    await platform_registry.close_all()
    await cache.close()
    logger.info("Spredd Terminal API stopped")


app = FastAPI(
    title="Spredd Terminal API",
    description="Prediction market trading API — market data, quotes, trade execution, positions, and arbitrage across Kalshi, Polymarket, Myriad, Opinion, and Limitless. https://spreddterminal.com",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from app.routes import arbitrage, auth, feed, feed_ws, markets, positions, trading, usage  # noqa: E402

app.include_router(auth.router, prefix="/v1/auth", tags=["Auth"])
app.include_router(markets.router, prefix="/v1", tags=["Markets"])
app.include_router(trading.router, prefix="/v1/trading", tags=["Trading"])
app.include_router(positions.router, prefix="/v1", tags=["Positions"])
app.include_router(arbitrage.router, prefix="/v1", tags=["Arbitrage"])
app.include_router(usage.router, prefix="/v1", tags=["Usage"])
app.include_router(feed.router, prefix="/v1/feed", tags=["Feed"])
app.include_router(feed_ws.router, prefix="/v1/feed", tags=["Feed WebSocket"])


@app.get("/health")
async def health():
    from sqlalchemy import text

    from app.db.engine import async_session

    # Check database
    db_ok = False
    try:
        async with async_session() as session:
            await session.execute(text("SELECT 1"))
            db_ok = True
    except Exception:
        pass

    # Check Redis
    redis_health = await cache.health_check()

    # Check platforms
    platform_count = len(platform_registry.all())

    return {
        "status": "ok" if db_ok else "degraded",
        "database": "connected" if db_ok else "disconnected",
        "redis": redis_health.get("status", "unavailable"),
        "platforms_registered": platform_count,
        "cache_stats": cache.cache_stats(),
    }
