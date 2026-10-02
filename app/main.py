"""
FastAPI application entrypoint.
"""

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.routers import (
    auth,
    farmers,
    buyers,
    orders,
    routes,
    forecasts,
    admin,
)

settings = get_settings()

app = FastAPI(
    title="Farm-to-Buyer Marketplace API",
    description=(
        "Connects buyers directly with farmers: demand matching, "
        "multi-farmer aggregation, route planning, payments, "
        "order management, and demand forecasting."
    ),
    version="0.2.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(HTTPException)
async def http_exception_handler(
    request: Request,
    exc: HTTPException,
):
    """
    Return application errors in the API format expected by the tests.

    If a route raises:

        HTTPException(
            status_code=409,
            detail={
                "success": False,
                "error": {
                    "code": "INSUFFICIENT_INVENTORY",
                    "message": "...",
                },
            },
        )

    the client receives:

        {
            "success": False,
            "error": {
                "code": "INSUFFICIENT_INVENTORY",
                "message": "..."
            }
        }

    FastAPI normally puts `detail` under a top-level "detail" key,
    which is why the tests were seeing KeyError: "error".
    """
    detail = exc.detail

    if isinstance(detail, dict):
        # Already in the application's expected error format.
        if "error" in detail:
            return JSONResponse(
                status_code=exc.status_code,
                content=detail,
            )

        # Support simple dict details too.
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "success": False,
                "error": detail,
            },
        )

    # Fallback for string/non-dict HTTPException details.
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "error": {
                "code": "HTTP_ERROR",
                "message": str(detail),
            },
        },
    )


# Phase 1 routers
app.include_router(auth.router)
app.include_router(farmers.router)
app.include_router(buyers.router)

# Phase 2 / Phase 3 routers
app.include_router(orders.router)
app.include_router(routes.router)
app.include_router(forecasts.router)
app.include_router(admin.router)


@app.get("/", tags=["health"])
def health_check():
    return {
        "status": "ok",
        "stripe_configured": settings.stripe_configured,
        "routing_configured": settings.routing_configured,
    }