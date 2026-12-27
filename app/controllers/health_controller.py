from app.config.db_config import get_db
from app.config.redis_config import get_redis
from app.core.errors import AppError

async def health():
    try:
        async with get_db().acquire() as conn:
            await conn.fetchval("SELECT 1")
        await get_redis().ping()
    except Exception as exc:
        raise AppError(503,"SERVICE_UNAVAILABLE","Database or Redis unavailable") from exc
    return {"status":"healthy","postgresql":"connected","redis":"connected"}
