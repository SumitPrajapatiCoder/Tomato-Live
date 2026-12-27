import json
import logging
from redis.exceptions import RedisError
from app.config.redis_config import get_redis

logger = logging.getLogger("tomato.events")

async def publish(order_id, event):
    try:
        await get_redis().publish(f"track:{order_id}", json.dumps(event))
    except RedisError:
        logger.exception("Tracking publish failed for order %s", order_id)

async def queue_dispatch(order_id):
    try:
        await get_redis().rpush("queue:dispatch", str(order_id))
    except RedisError:
        # The worker also scans durable READY orders, so this is only a wake-up hint.
        logger.exception("Dispatch hint failed for order %s", order_id)
