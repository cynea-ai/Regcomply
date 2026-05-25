import logging
import sys
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import engine, async_session
from app.models import Base
from app.routers import auth, entities, regulations, obligations, compliance, dashboard, alerts, copilot
from app.routers import onboarding, export, pipeline, feedback
from app.middleware import StructuredLoggingMiddleware, RateLimitMiddleware

settings = get_settings()

# ── Sentry (optional) ────────────────────────────────────────────────────

if settings.SENTRY_DSN:
    try:
        import sentry_sdk
        from sentry_sdk.integrations.fastapi import FastApiIntegration
        from sentry_sdk.integrations.sqlalchemy import SqlalchemyIntegration

        sentry_sdk.init(
            dsn=settings.SENTRY_DSN,
            environment=settings.ENVIRONMENT,
            traces_sample_rate=0.2,
            profiles_sample_rate=0.1,
            integrations=[FastApiIntegration(), SqlalchemyIntegration()],
        )
    except ImportError:
        pass

# ── Structured logging ───────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create tables on startup (dev convenience)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Seed reference data
    from app.pipeline.seed_reference import seed_all_reference_data
    async with async_session() as db:
        counts = await seed_all_reference_data(db)
        if any(v > 0 for v in counts.values()):
            print(f"Seeded reference data: {counts}")

    yield


app = FastAPI(
    title="RegComply API",
    description="AI-native multi-jurisdiction regulatory compliance platform",
    version="0.2.0",
    lifespan=lifespan,
)

# Middleware (order matters: first added = outermost)
app.add_middleware(StructuredLoggingMiddleware)
app.add_middleware(RateLimitMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(auth.router)
app.include_router(entities.router)
app.include_router(regulations.router)
app.include_router(obligations.router)
app.include_router(compliance.router)
app.include_router(dashboard.router)
app.include_router(alerts.router)
app.include_router(copilot.router)
app.include_router(onboarding.router)
app.include_router(export.router)
app.include_router(pipeline.router)
app.include_router(feedback.router)


@app.get("/api/health")
async def health():
    return {
        "status": "ok",
        "service": "regcomply-api",
        "version": "0.2.0",
        "environment": settings.ENVIRONMENT,
    }
