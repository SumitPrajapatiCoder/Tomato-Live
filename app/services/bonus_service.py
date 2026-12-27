from app.config.settings import settings
from app.config.db_config import get_db
from app.config.redis_config import get_redis
from app.core import route_planner as plan
from app.core.dispatch_policy import batch_limits
from app.repositories import bonus_repository as repo,order_repository as orders,offer_repository as offers,user_repository as users
from app.services.rider_service import check_rider_access
def capacity_limit(rider):
    return min(2,rider["capacity"]) if settings.dispatch_batching_enabled else rider["capacity"]
async def positions(redis,ids):
    result={}
    for i in range(0,len(ids),500):
        batch=ids[i:i+500]
        raw=await redis.geopos("riders:geo",*(str(rid) for rid in batch))
        result.update({rid:(float(p[1]),float(p[0])) for rid,p in zip(batch,raw) if p is not None})
    return result
def compatible(origin,old,new):
    return plan.batch_plan(origin,old,new,pickup_radius=settings.batch_pickup_radius_km,drop_radius=settings.batch_drop_radius_km,max_extra=settings.batch_max_extra_km,min_saving=settings.batch_min_saving_km)
def rank(ordered,history,coords,workloads,demand,row):
    target=plan.pickup(row)
    supply=plan.zone_supply(coords,settings.surge_zone_degrees)
    scores=[]
    for index,rid in enumerate(ordered):
        loc=coords.get(rid)
        if not loc:continue
        score=plan.distance(loc,target)
        jobs=workloads.get(rid,[])
        if settings.dispatch_batching_enabled and jobs:
            batch=compatible(loc,jobs,row)
            if batch is None:continue
            # Prefer compatible routes only within a bounded distance preference.
            score-=min(.75,batch["saving_km"]*.25)
        if settings.dispatch_surge_enabled:
            score+=plan.surge_penalty(loc,target,demand,supply,step=settings.surge_zone_degrees,weight=settings.surge_weight_km,cap=settings.surge_max_penalty_km)
        scores.append((rid,score,index))
    # Preserve fresh-before-retry; retries keep history ordering.
    return [rid for rid,score,index in sorted(scores,key=lambda x:(x[0] in history,history.get(x[0]) if x[0] in history else 0, x[1], x[2]))]
async def route_plan(rider_id,actor):
    check_rider_access(rider_id,actor)
    async with get_db().acquire() as conn:
        await users.require_rider(conn,rider_id)
        jobs=await orders.rider_active_orders(conn,rider_id)
    redis=get_redis()
    online=bool(await redis.exists(f"rider:last_seen:{rider_id}"))
    coords=await positions(redis,[rider_id]) if online else {}
    pos=coords.get(rider_id)
    result=plan.recommended_route(pos,jobs,**(batch_limits() if settings.dispatch_batching_enabled else {})) if pos is not None else None
    return {"rider_id":str(rider_id),"online":online,"active_orders":len(jobs),"batching_enabled":settings.dispatch_batching_enabled,"surge_enabled":settings.dispatch_surge_enabled,
      "route_distance_km":round(result["distance_km"],3) if result else None,"stops":result["stops"] if result else [],
      "algorithm":"distance_estimate","note":"Suggested sequence using coordinates; follow legal road routes. Not turn-by-turn navigation."}
async def pressure_dashboard():
    async with get_db().acquire() as conn:
        demand=await repo.demand_by_zone(conn,settings.surge_zone_degrees)
        rows=await conn.fetch("SELECT id FROM users WHERE role='rider' AND account_state='ACTIVE'")
        ids=[r["id"] for r in rows]
        eligible=[]
        for i in range(0,len(ids),500):
            eligible.extend(r["id"] for r in await offers.available_candidate_ids(conn,ids[i:i+500]))
        if settings.dispatch_batching_enabled:
            workload=await repo.workloads(conn,eligible)
            eligible=[rid for rid in eligible if len(workload.get(rid,[]))<2]
    redis=get_redis();online=[]
    for i in range(0,len(eligible),500):
        batch=eligible[i:i+500]
        flags=await redis.mget([f"rider:last_seen:{rid}" for rid in batch])
        online.extend(r for r,f in zip(batch,flags) if f is not None)
    coords=await positions(redis,online)
    supply=plan.zone_supply(coords,settings.surge_zone_degrees)
    zones=[{"zone":f"{key[0]}:{key[1]}","ready_orders":demand.get(key,0),"available_riders":supply.get(key,0),"pressure_ratio":round(plan.pressure(key,demand,supply),2)} for key in set(demand)|set(supply)]
    zones.sort(key=lambda r:(-r["pressure_ratio"],r["zone"]))
    return {"batching_enabled":settings.dispatch_batching_enabled,"surge_enabled":settings.dispatch_surge_enabled,"zones":zones[:100],"zone_degrees":settings.surge_zone_degrees}
