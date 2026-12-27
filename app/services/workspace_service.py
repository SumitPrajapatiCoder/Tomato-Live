from app.config.db_config import get_db
from app.repositories import workspace_repository as repo
from app.services.order_service import serialize_order

async def restaurant_queue(actor,limit,offset):
    async with get_db().acquire() as conn:
        rows=await repo.restaurant_queue(conn,actor.id,limit,offset)
    return {"orders":[{**serialize_order(row),"customer_name":row["customer_name"],"created_at":row["created_at"].isoformat()} for row in rows],"limit":limit,"offset":offset}

async def rider_jobs(actor,limit,offset):
    async with get_db().acquire() as conn:
        rows=await repo.rider_jobs(conn,actor.id,limit,offset)
    return {"orders":[{**serialize_order(row),"restaurant_name":row["restaurant_name"],"created_at":row["created_at"].isoformat(),
        "pickup":{"lat":row["pickup_lat"],"lng":row["pickup_lng"]},"dropoff":{"lat":row["drop_lat"],"lng":row["drop_lng"]}} for row in rows],"limit":limit,"offset":offset}
