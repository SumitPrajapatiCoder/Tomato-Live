from app.config.db_config import get_db
from app.config.redis_config import get_redis
from app.repositories import dashboard_repository as dashboard,order_repository as orders,offer_repository as offers
from app.services.order_service import serialize_order

async def summary(actor):
    async with get_db().acquire() as conn:
        stats=await dashboard.counts(conn,actor)
        recent=await orders.actor_orders(conn,actor,5,0)
        pending=await offers.pending_for_rider(conn,actor.id) if actor.role=="rider" else None
    result={"counts":dict(stats),"recent_orders":[serialize_order(row) for row in recent]}
    if actor.role=="rider":
        result["pending_offers"]=len(pending)
        result["online"]=bool(await get_redis().exists(f"rider:last_seen:{actor.id}"))
    return result
