import asyncpg
from app.config.settings import settings

_pool: asyncpg.Pool | None = None

async def init_db() -> asyncpg.Pool:
    global _pool
    if _pool is None:
        _pool = await asyncpg.create_pool(settings.database_url, min_size=1, max_size=settings.db_pool_max_size, command_timeout=15)
    return _pool

def get_db() -> asyncpg.Pool:
    if _pool is None:
        raise RuntimeError("Database not initialized")
    return _pool

async def close_db() -> None:
    global _pool
    if _pool is not None:
        await _pool.close()
        _pool = None
