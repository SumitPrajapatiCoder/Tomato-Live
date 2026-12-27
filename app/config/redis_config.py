from redis.asyncio import Redis
from app.config.settings import settings

_client: Redis | None = None

async def init_redis() -> Redis:
    global _client
    if _client is None:
        client = Redis.from_url(settings.redis_url, decode_responses=True, socket_connect_timeout=5, socket_timeout=40)
        try:
            await client.ping()
        except BaseException:
            await client.aclose()
            raise
        _client = client
    return _client

def get_redis() -> Redis:
    if _client is None:
        raise RuntimeError("Redis not initialized")
    return _client

async def close_redis() -> None:
    global _client
    if _client is not None:
        await _client.aclose()
        _client = None
