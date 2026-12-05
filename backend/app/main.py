from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from fastapi import FastAPI, HTTPException, status

from app.database import (
    close_mongo_connection,
    connect_to_mongo,
    get_database,
)
from app.routers.orders import router as orders_router
from app.routers.products import router as products_router
from app.routers.users import router as users_router
from app.web import router as web_router


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    await connect_to_mongo()
    try:
        yield
    finally:
        await close_mongo_connection()


app = FastAPI(
    title="TechGear API",
    description=(
        "API de catálogo de productos, usuarios y pedidos de TechGear. "
        "Tienda web disponible en /tienda."
    ),
    version="0.2.0",
    lifespan=lifespan,
)
app.include_router(products_router)
app.include_router(users_router)
app.include_router(orders_router)
app.include_router(web_router)


@app.get("/", tags=["Sistema"])
async def root() -> dict[str, str]:
    return {"message": "¡API de TechGear funcionando correctamente!"}


@app.get("/health", tags=["Sistema"])
async def health_check() -> dict[str, str]:
    """Liveness: Render solo necesita saber que el proceso responde."""
    return {"status": "ok"}


@app.get("/health/db", tags=["Sistema"])
async def health_check_database() -> dict[str, str]:
    """Readiness: confirma que MongoDB responde."""
    try:
        await get_database().command("ping")
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="La base de datos no está disponible.",
        ) from exc
    return {"status": "ok", "database": "up"}
