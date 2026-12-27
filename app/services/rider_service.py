from app.config.db_config import get_db
from app.config.redis_config import get_redis
from app.config.settings import settings
from app.core.errors import AppError, forbidden
from app.core.geo import haversine_km, estimate_eta_seconds
from app.core.route_planner import dropoff_etas
from app.core.dispatch_policy import batch_limits
from app.repositories import user_repository as users, order_repository as orders
from app.services.events_service import publish

def check_rider_access(rider_id,actor):
    if actor.role!="admin" and not (actor.role=="rider" and actor.id==rider_id):
        raise forbidden()

async def location(rider_id,req,actor):
    check_rider_access(rider_id,actor)
    async with get_db().acquire() as conn:
        await users.require_rider(conn,rider_id)
        active=await orders.rider_active_orders(conn,rider_id)
    redis=get_redis()
    async with redis.pipeline(transaction=True) as pipe:
        pipe.geoadd("riders:geo",(req.lng,req.lat,str(rider_id)))
        pipe.set(f"rider:last_seen:{rider_id}","online",ex=settings.rider_offline_seconds)
        await pipe.execute()
    etas=dropoff_etas((req.lat,req.lng),active,**batch_limits()) if settings.dispatch_batching_enabled and len(active)>1 else {}
    for order in active:
        if order["status"]=="READY":
            km=haversine_km(req.lat,req.lng,order["pickup_lat"],order["pickup_lng"])+haversine_km(order["pickup_lat"],order["pickup_lng"],order["drop_lat"],order["drop_lng"])
        else:
            km=haversine_km(req.lat,req.lng,order["drop_lat"],order["drop_lng"])
        await publish(order["id"],{"type":"location","rider_id":str(rider_id),"lat":req.lat,"lng":req.lng,"eta_seconds":etas.get(str(order["id"]),estimate_eta_seconds(km))})
    return {"rider_id":str(rider_id),"status":"ok"}
