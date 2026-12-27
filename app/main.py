import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config.settings import settings
from app.config.db_config import init_db,close_db
from app.config.redis_config import init_redis,close_redis
from app.middleware.error_handler import register_error_handlers
from app.middleware.request_id import RequestIdMiddleware
from app.routes.api_router import api_router

logging.basicConfig(level=logging.INFO,format="%(asctime)s %(levelname)s %(name)s %(message)s")

@asynccontextmanager
async def lifespan(app):
    try:
        await init_db()
        await init_redis()
        yield
    finally:
        try:
            await close_redis()
        finally:
            await close_db()

app=FastAPI(title="Tomato Live API",version="0.7.0",lifespan=lifespan)
register_error_handlers(app)
app.add_middleware(RequestIdMiddleware)
app.add_middleware(CORSMiddleware,allow_origins=[o.strip() for o in settings.cors_origins.split(",") if o.strip()],
                   allow_methods=["GET","POST","PUT","DELETE","OPTIONS"],allow_headers=["Authorization","Content-Type","Idempotency-Key","X-Signature"],
                   expose_headers=["X-Request-ID"])
app.include_router(api_router)

@app.get("/",tags=["Health"])
async def root():
    return {"service":"Tomato Live","docs":"/docs","health":"/api/health"}
