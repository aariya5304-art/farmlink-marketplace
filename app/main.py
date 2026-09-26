"""
FastAPI application entrypoint.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.routers import auth, farmers, buyers

settings = get_settings()

app = FastAPI(
    title="Farm-to-Buyer Marketplace API",
    description=(
        "Connects buyers directly with farmers: demand matching, "
        "multi-farmer aggregation, route planning, and payments."
    ),
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(farmers.router)
app.include_router(buyers.router)


@app.get("/", tags=["health"])
def health_check():
    return {
        "status": "ok",
        "stripe_configured": settings.stripe_configured,
        "routing_configured": settings.routing_configured,
    }
