from app.config.redis_config import get_redis
from app.config.settings import settings
from app.config.db_config import get_db
from app.repositories.order_repository import rider_active_orders
from app.core.route_planner import dropoff_etas
from app.core.dispatch_policy import batch_limits
from app.core.geo import haversine_km,estimate_eta_seconds
from app.services.order_service import get_record
from app.services.support_router import choose_tool
from datetime import datetime,timezone

async def delivery_snapshot(row):
    redis=get_redis()
    rid=row["rider_id"]
    online=bool(row["status"] not in {"DELIVERED","CANCELLED"} and rid and await redis.exists(f"rider:last_seen:{rid}"))
    position=None
    if online:
        coords=await redis.geopos("riders:geo",str(rid))
        if coords and coords[0]:
            lng,lat=coords[0]
            position={"lat":lat,"lng":lng}
    leg=haversine_km(row["pickup_lat"],row["pickup_lng"],row["drop_lat"],row["drop_lng"])
    if row["status"]=="DELIVERED":
        reason,eta="DELIVERED",0
    elif row["status"]=="CANCELLED":
        reason,eta="CANCELLED",0
    else:
        if row["payment_status"]!="PAID":
            reason="PAYMENT_PENDING"
        elif row["status"] in ("PLACED","ACCEPTED"):
            age=(datetime.now(timezone.utc)-row["updated_at"]).total_seconds()
            reason="PREP_DELAY" if age>900 else "PREPARING"
        elif not rid:
            reason="NO_RIDER_AVAILABLE"
        elif not online:
            reason="RIDER_OFFLINE_OR_STALLED"
        else:
            reason="ON_TRACK"
        if position:
            lat,lng=position["lat"],position["lng"]
            if row["status"]=="PICKED_UP":
                leg=haversine_km(lat,lng,row["drop_lat"],row["drop_lng"])
            elif row["status"]=="READY":
                leg+=haversine_km(lat,lng,row["pickup_lat"],row["pickup_lng"])
        eta=estimate_eta_seconds(leg)
        if settings.dispatch_batching_enabled and position and rid:
            async with get_db().acquire() as conn:
                jobs=await rider_active_orders(conn,rid)
            if len(jobs)>1:
                eta=dropoff_etas((position['lat'],position['lng']),jobs,**batch_limits()).get(str(row['id']),eta)
    return {"order_id":str(row["id"]),"status":row["status"],"delay_reason":reason,"eta_seconds":eta,
            "rider_id":str(rid) if rid else None,"rider_location":position,"rider_online":online,
            "pickup":{"lat":row["pickup_lat"],"lng":row["pickup_lng"]},
            "dropoff":{"lat":row["drop_lat"],"lng":row["drop_lng"]}}

REASONS={"DELIVERED":"The order has been delivered.","CANCELLED":"The order was cancelled.","PAYMENT_PENDING":"Payment is not confirmed yet.","PREPARING":"The order is awaiting acceptance or preparation.","PREP_DELAY":"The order has been in acceptance or preparation for more than 15 minutes.","NO_RIDER_AVAILABLE":"No rider is assigned yet; dispatch is looking for an available rider.","RIDER_OFFLINE_OR_STALLED":"The assigned rider has no recent location ping.","ON_TRACK":"The assigned rider has a recent location ping."}
def grounded_answer(snap,tool):
    # Render facts only; even an unavailable/malicious model cannot invent a status.
    status=snap["status"].replace("_"," ").lower()
    reason=REASONS[snap["delay_reason"]]
    eta=snap["eta_seconds"]
    if snap["status"] in {"DELIVERED","CANCELLED"}:return reason
    timing=" Estimated travel duration: "+str(max(1,(eta+59)//60))+" min (distance-based; excludes uncertain wait and traffic)."
    return ("Current status: "+status+". "+reason+timing) if tool=="lookup_order" else reason+" Current status: "+status+"."+timing
async def ask(req,actor):
    # Authorization occurs BEFORE the optional network call.
    row=await get_record(req.order_id,actor)
    tool,mode=await choose_tool(req.question)
    # Execute the selected tool against a fresh authorized record, not model-supplied data.
    snap=await delivery_snapshot(await get_record(req.order_id,actor))
    return {**{k:snap[k] for k in ("order_id","status","delay_reason","eta_seconds")},"answer":grounded_answer(snap,tool),"tool":tool,"mode":mode}
