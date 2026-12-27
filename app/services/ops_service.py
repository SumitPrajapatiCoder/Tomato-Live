import logging
from redis.exceptions import RedisError
from app.config.db_config import get_db
from app.config.redis_config import get_redis
from app.core.errors import AppError,forbidden,not_found
from app.repositories import ops_repository as repo,order_repository as orders,user_repository as users
from app.services.order_service import can_read
logger=logging.getLogger(__name__)
def next_state(state,action):
    if state=="DELETED":raise AppError(409,"ACCOUNT_DELETED","Deleted accounts cannot be unlocked")
    target={"block":"BLOCKED","unlock":"ACTIVE","delete":"DELETED"}[action]
    if action=="unlock" and state!="BLOCKED" and state!=target:raise AppError(409,"INVALID_STATE","Account is not blocked")
    return target
async def moderate(actor,uid,req):
    async with get_db().acquire() as conn:
        async with conn.transaction():
            await users.lock_active_accounts(conn,{actor.id:"admin"})
            row=await repo.lock_account(conn,uid)
            if not row:raise not_found("Account")
            if row["role"]=="admin" or uid==actor.id:raise forbidden()
            target=next_state(row["account_state"],req.action)
            if target==row["account_state"]:return {"id":str(uid),"account_state":target}
            if target!="ACTIVE" and await repo.active_orders(conn,row):
                raise AppError(409,"ACTIVE_ORDERS","Resolve all active orders before blocking or deleting this account")
            updated=await repo.change_state(conn,row,actor.id,target,req.reason)
            role=row["role"]
    if role=="rider" and target!="ACTIVE":
        try:
            async with get_redis().pipeline(transaction=True) as p:
                p.delete(f"rider:last_seen:{uid}");p.zrem("riders:geo",str(uid));await p.execute()
        except RedisError:logger.exception("Presence cleanup failed; DB state still blocks dispatch")
    return {"id":str(uid),"account_state":updated["account_state"]}
def category_json(row):return {"id":str(row["id"]),"name":row["name"]}
async def add_category(actor,req):
    async with get_db().acquire() as conn:
        async with conn.transaction():
            await users.lock_active_accounts(conn,{actor.id:"restaurant"})
            row=await repo.add_category(conn,actor.id,req.name)
            if not row:raise AppError(409,"DUPLICATE_CATEGORY","Category already exists")
            return category_json(row)
async def delete_item(actor,iid):
    async with get_db().acquire() as conn:
        async with conn.transaction():
            await users.lock_active_accounts(conn,{actor.id:"restaurant"})
            if not await repo.archive_item(conn,actor.id,iid):raise not_found("Menu item")
    return {"id":str(iid),"deleted":True}
async def public_categories():
    async with get_db().acquire() as conn:return {"categories":[r["name"] for r in await repo.public_categories(conn)]}
def review_json(r):
    if not r:return None
    return {"order_id":str(r["order_id"]),"restaurant_rating":r["restaurant_rating"],"rider_rating":r["rider_rating"],"comment":r["comment"],"created_at":r["created_at"].isoformat()}
async def submit_review(actor,oid,req):
    async with get_db().acquire() as conn:
        async with conn.transaction():
            row=await orders.find_order(conn,oid,lock=True)
            if not row:raise not_found()
            if actor.role!="customer" or row["customer_id"]!=actor.id:raise forbidden()
            await users.lock_active_accounts(conn,{actor.id:"customer"})
            if row["status"]!="DELIVERED":raise AppError(409,"NOT_DELIVERED","Review available only after delivery")
            if req.rider_rating is not None and not row["rider_id"]:raise AppError(422,"NO_RIDER","No rider was assigned")
            result=await repo.insert_review(conn,row,req)
            if not result:raise AppError(409,"REVIEW_EXISTS","You already reviewed this order")
            return review_json(result)
async def get_review(actor,oid):
    async with get_db().acquire() as conn:
        row=await orders.find_order(conn,oid)
        if not row:raise not_found()
        if not can_read(row,actor):raise forbidden()
        review=review_json(await repo.review(conn,oid))
        return {"review":review,"can_review":actor.role=="customer" and row["status"]=="DELIVERED" and not review,"has_rider":bool(row["rider_id"])}
async def list_reviews(actor,limit,offset):
    async with get_db().acquire() as conn:
        result=await repo.reviews(conn,actor,limit,offset)
        return {"reviews":[review_json(r) for r in result],"limit":limit,"offset":offset}
