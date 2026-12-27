import asyncio,logging
from uuid import UUID
from app.config.db_config import get_db,init_db,close_db
from app.config.redis_config import get_redis,init_redis,close_redis
from app.config.settings import settings
from app.repositories.order_repository import ready_orders
from app.services.dispatch_service import dispatch_order
logger=logging.getLogger("tomato.worker")
async def process(order_id):
    try:
        offer=await dispatch_order(order_id)
        if offer:logger.info("Created offer %s for order %s",offer,order_id)
    except Exception:logger.exception("Dispatch failed for %s; eligible orders will be retried",order_id)
async def run_worker():
    logging.basicConfig(level=logging.INFO,format="%(asctime)s %(levelname)s %(message)s")
    try:
        await init_db()
        await init_redis()
        logger.info("Dispatch worker ready")
        sem=asyncio.Semaphore(settings.dispatch_parallelism)
        async def bounded(oid):
            async with sem:await process(oid)
        while True:
            try:
                redis=get_redis()
                hint=await redis.blpop("queue:dispatch",timeout=settings.dispatch_poll_seconds)
                ids=set()
                if hint:
                    values=[hint[1]]+(await redis.lpop("queue:dispatch",settings.dispatch_batch_size-1) or [])
                    for value in values:
                        try:ids.add(UUID(value))
                        except (ValueError,TypeError):logger.warning("Ignoring malformed dispatch hint")
                # Durable DB recovery after missed queue writes, worker crashes, and expirations.
                async with get_db().acquire() as conn:
                    rows=await ready_orders(conn,settings.dispatch_batch_size)
                ids.update(r["id"] for r in rows)
                await asyncio.gather(*(bounded(oid) for oid in ids))
            except Exception:
                logger.exception("Worker polling failed; retrying")
                await asyncio.sleep(settings.dispatch_poll_seconds)
    finally:
        try:await close_redis()
        finally:await close_db()
def main():
    try:asyncio.run(run_worker())
    except KeyboardInterrupt:logger.info("Dispatch worker stopped")
