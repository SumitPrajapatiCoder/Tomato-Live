from uuid import UUID,uuid4
from app.config.db_config import get_db
from app.config.redis_config import get_redis
from app.config.settings import settings
from app.core.errors import AppError
from app.repositories import order_repository as orders,offer_repository as offers,user_repository as users
from app.services.rider_service import check_rider_access
from app.services.events_service import publish
from app.services import bonus_service as bonus
from app.repositories import bonus_repository as bonus_repo
async def list_offers(rider_id,actor):
    check_rider_access(rider_id,actor)
    async with get_db().acquire() as conn:
        await users.require_rider(conn,rider_id)
        rows=await offers.pending_for_rider(conn,rider_id)
    return {"offers":[{"offer_id":str(row["id"]),"order_id":str(row["order_id"]),"expires_at":row["expires_at"].isoformat()} for row in rows]}
async def accept_offer(rider_id,offer_id,actor):
    check_rider_access(rider_id,actor)
    async with get_db().acquire() as conn:
        async with conn.transaction():
            initial=await offers.get_offer(conn,offer_id)
            if not initial or initial["rider_id"]!=rider_id:
                raise AppError(409,"OFFER_UNAVAILABLE","Offer is unavailable")
            order=await orders.find_order(conn,initial["order_id"],lock=True)
            offer=await offers.get_offer(conn,offer_id,lock=True)
            if not offer or offer["status"]!="PENDING" or not offer["valid"]:
                raise AppError(409,"OFFER_UNAVAILABLE","Offer is expired or already resolved")
            if not order or order["status"]!="READY" or order["rider_id"] is not None:
                raise AppError(409,"ORDER_ASSIGNED","Order is no longer available")
            rider=await users.require_rider(conn,rider_id,lock=True)
            if not await get_redis().exists(f"rider:last_seen:{rider_id}"):
                raise AppError(409,"RIDER_OFFLINE","Send a fresh location ping")
            active=await orders.active_count(conn,rider_id)
            if active>=bonus.capacity_limit(rider):
                raise AppError(409,"CAPACITY_REACHED","Rider at capacity")
            if settings.dispatch_batching_enabled and active:
                current=await bonus.positions(get_redis(),[rider_id])
                jobs=await orders.rider_active_orders(conn,rider_id)
                if rider_id not in current or not bonus.compatible(current[rider_id],jobs,order):
                    raise AppError(409,'BATCH_ROUTE_CHANGED','Order no longer fits the current route; wait for another offer')
            # Check clock_timestamp AFTER waiting for rider/order locks.
            if not await offers.still_valid(conn,offer_id):
                raise AppError(409,"OFFER_UNAVAILABLE","Offer expired while waiting")
            await orders.assign_rider(conn,order["id"],rider_id)
            await offers.accept(conn,offer_id,order["id"])
    await publish(order["id"],{"type":"assignment","rider_id":str(rider_id),"status":"READY"})
    return {"accepted":True,"offer_id":str(offer_id),"order_id":str(order["id"])}
def candidate_order(online,history):
    return [r for r in online if r not in history]+sorted((r for r in online if r in history),key=lambda r:history[r])
async def dispatch_order(order_id):
    redis=get_redis()
    async with get_db().acquire() as conn:
        snapshot=await orders.find_order(conn,order_id)
        if not snapshot or snapshot["status"]!="READY" or snapshot["rider_id"] is not None:return None
        raw=await redis.geosearch("riders:geo",longitude=snapshot["pickup_lng"],latitude=snapshot["pickup_lat"],
                                  radius=settings.dispatch_radius_km,unit="km",sort="ASC")
        ids=[]
        for value in raw:
            try:ids.append(UUID(value))
            except (ValueError,TypeError):continue
        online=[]
        # Batched presence checks instead of one round trip per rider.
        for n in range(0,len(ids),500):
            chunk=ids[n:n+500]
            flags=await redis.mget([f"rider:last_seen:{rid}" for rid in chunk])
            online.extend(r for r,flag in zip(chunk,flags) if flag is not None)
        async with conn.transaction():
            row=await orders.find_order(conn,order_id,lock=True)
            if not row or row["status"]!="READY" or row["rider_id"] is not None:return None
            await offers.expire_for_order(conn,order_id)
            if await offers.pending_for_order(conn,order_id) or not online:return None
            history={r["rider_id"]:r["last_at"] for r in await offers.last_offered(conn,order_id)}
            eligible={r["id"] for r in await offers.available_candidate_ids(conn,online)}
            ranked=candidate_order(online,history)
            if settings.dispatch_batching_enabled or settings.dispatch_surge_enabled:
                coords=await bonus.positions(redis,[rid for rid in ranked if rid in eligible])
                workload=await bonus_repo.workloads(conn,list(coords)) if settings.dispatch_batching_enabled else {}
                demand=await bonus_repo.demand_by_zone(conn,settings.surge_zone_degrees) if settings.dispatch_surge_enabled else {}
                ranked=bonus.rank(ranked,history,coords,workload,demand,row)
            for rid in ranked:
                if rid not in eligible:continue
                # Order locked first, rider locked second. SKIP LOCKED allows parallel
                # workers to choose another candidate rather than queue on a busy rider.
                rider=await offers.lock_candidate(conn,rid)
                if not rider:continue
                if not await redis.exists(f"rider:last_seen:{rid}"):continue
                active=await orders.active_count(conn,rid)
                pending=await offers.reservation_count(conn,rid)
                if active+pending>=bonus.capacity_limit(rider):continue
                if settings.dispatch_batching_enabled and active+pending:
                    # Re-read route reservations while holding rider lock.
                    current=await bonus.positions(redis,[rid])
                    jobs=(await bonus_repo.workloads(conn,[rid])).get(rid,[])
                    if rid not in current or not bonus.compatible(current[rid],jobs,row):continue
                offer_id=uuid4()
                await offers.insert_offer(conn,offer_id,order_id,rid,settings.offer_ttl_seconds)
                return offer_id
    return None
