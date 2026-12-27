from app.config.db_config import get_db
from app.config.redis_config import get_redis
from app.core.errors import forbidden,not_found
from datetime import datetime,timezone
from app.repositories import admin_repository as repo,dashboard_repository,order_repository
from app.services.order_service import serialize_order
from app.repositories.ops_repository import audit

async def ensure_admin(conn,actor):
    # Require the actual DB account role too, not only frontend role or JWT string.
    if actor.role!="admin" or await conn.fetchval("SELECT role FROM users WHERE id=$1",actor.id)!="admin":
        raise forbidden()

async def rider_presence(ids):
    redis=get_redis()
    result={}
    for offset in range(0,len(ids),500):
        group=ids[offset:offset+500]
        values=await redis.mget([f"rider:last_seen:{uid}" for uid in group])
        result.update({str(uid):value is not None for uid,value in zip(group,values)})
    return result

def account_json(row,stats=None,online=None):
    if stats is None:
        counts={k:int(row[k]) for k in ("total_orders","active_orders","delivered_orders","paid_orders")}
    else:
        counts={"total_orders":stats["total"],"active_orders":stats["active"],"delivered_orders":stats["delivered"],"paid_orders":stats["paid"]}
    return {"id":str(row["id"]),"role":row["role"],"name":row["display_name"] or row["role"].capitalize()+" "+str(row["id"])[:8],
        "email":row["email"],"created_at":row["created_at"].isoformat(),
        "account_type":"registered" if row["email"] else "test","account_state":row.get("account_state","ACTIVE"),
        "capacity":row["capacity"] if row["role"]=="rider" else None,
        "online":(online if row.get("account_state","ACTIVE")=="ACTIVE" else False) if row["role"]=="rider" else None,**counts}

async def summary(actor):
    async with get_db().acquire() as conn:
        await ensure_admin(conn,actor)
        roles={"customer":0,"restaurant":0,"rider":0,"admin":0}
        roles.update({row["role"]:row["count"] for row in await repo.role_counts(conn)})
        stats=await dashboard_repository.counts(conn,actor)
        recent=await order_repository.actor_orders(conn,actor,8,0)
        riders=await repo.rider_ids(conn)
        active_rows=await repo.active_delay_rows(conn)
    presence=await rider_presence([r["id"] for r in riders])
    delays={}
    now=datetime.now(timezone.utc)
    for r in active_rows:
        if r["payment_status"]!="PAID":reason="PAYMENT_PENDING"
        elif r["status"] in ("PLACED","ACCEPTED"):reason="PREP_DELAY" if (now-r["updated_at"]).total_seconds()>900 else "PREPARING"
        elif not r["rider_id"]:reason="NO_RIDER_AVAILABLE"
        elif not presence.get(str(r["rider_id"]),False):reason="RIDER_OFFLINE_OR_STALLED"
        else:reason="ON_TRACK"
        delays[reason]=delays.get(reason,0)+1
    return {"users":roles,"orders":dict(stats),"online_riders":sum(presence.values()),"recent_orders":[serialize_order(r) for r in recent],"delay_reasons":delays}

async def users(actor,role,search,limit,offset):
    async with get_db().acquire() as conn:
        await ensure_admin(conn,actor)
        total,rows=await repo.accounts(conn,role,search.strip(),limit,offset)
    presence=await rider_presence([r["id"] for r in rows]) if role=="rider" else {}
    return {"users":[account_json(row,online=presence.get(str(row["id"]))) for row in rows],"total":total,"limit":limit,"offset":offset}

async def user_detail(actor,uid):
    async with get_db().acquire() as conn:
        await ensure_admin(conn,actor)
        row=await repo.account(conn,uid)
        if row is None:
            raise not_found("Account")
        stats,recent=await repo.account_activity(conn,row)
        history=await audit(conn,uid)
    online=None
    if row["role"]=="rider":
        online=(await rider_presence([row["id"]])).get(str(row["id"]),False)
    return {"user":account_json(row,stats,online),"recent_orders":[serialize_order(r) for r in recent],"audit":[{"id":str(r["id"]),"admin_id":str(r["admin_id"]),"previous_state":r["previous_state"],"new_state":r["new_state"],"reason":r["reason"],"created_at":r["created_at"].isoformat()} for r in history]}
