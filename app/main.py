from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.features.admin.router import router as admin_router
from app.features.auth.router import router as auth_router
from app.features.cart.router import cart_router, wishlist_router
from app.features.categories.router import router as categories_router
from app.core.config import get_settings
from app.core.exceptions import install_exception_handlers
from app.core.logging import configure_logging
from app.db.base import Base
from app.db.session import engine
from app.features.coupons.router import router as coupons_router
from app.features.inventory.router import router as inventory_router
from app.middleware.rate_limit import RateLimitMiddleware
from app.middleware.request_context import RequestContextMiddleware
from app.features.notifications.router import router as notifications_router
from app.features.orders.router import router as orders_router
from app.features.payments.router import router as payments_router
from app.features.products.router import router as products_router
from app.features.reviews.router import router as reviews_router
from app.features.users.router import router as users_router

settings = get_settings()
configure_logging()


@asynccontextmanager
async def lifespan(_: FastAPI):
    if settings.auto_create_tables:
        Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.api_version,
    debug=settings.debug,
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(RequestContextMiddleware)
app.add_middleware(RateLimitMiddleware)
install_exception_handlers(app)


@app.get("/health", tags=["System"])
def health_check():
    return {"status": "ok", "service": settings.app_name, "version": settings.api_version}


for api_router in (
    auth_router,
    users_router,
    categories_router,
    products_router,
    wishlist_router,
    cart_router,
    coupons_router,
    orders_router,  
    payments_router,
    inventory_router,
    reviews_router,
    notifications_router,
    admin_router,
):
    app.include_router(api_router, prefix=settings.api_prefix)

