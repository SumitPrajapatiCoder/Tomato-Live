import hashlib
import json
from decimal import Decimal
from uuid import uuid4
from app.config.db_config import get_db
from app.core.errors import AppError, forbidden, not_found
from app.repositories import order_repository as orders, idempotency_repository as idem, user_repository as users, offer_repository as offers
from app.services.events_service import publish, queue_dispatch

NEXT = {"PLACED":{"ACCEPTED","CANCELLED"}, "ACCEPTED":{"READY","CANCELLED"}, "READY":{"PICKED_UP","CANCELLED"}, "PICKED_UP":{"DELIVERED"}}

def can_read(order, actor):
    if actor is None:
        return True  # anonymous access is gated by tracking_auth, local development only
    field = {"customer":"customer_id", "restaurant":"restaurant_id", "rider":"rider_id"}.get(actor.role)
    return actor.role == "admin" or (field is not None and order[field] == actor.id)

def serialize_order(row):
    return {"id":str(row["id"]), "status":row["status"], "total":float(row["total"]),
            "rider_id":str(row["rider_id"]) if row["rider_id"] else None, "payment_status":row["payment_status"]}

def request_digest(req):
    # Normalize decimal amounts so equivalent numeric representations replay identically.
    payload = req.model_dump(mode="json")
    payload["total"] = format(req.total.quantize(Decimal("0.01")), "f")
    raw = json.dumps(payload, sort_keys=True, separators=(",",":"))
    return hashlib.sha256(raw.encode()).hexdigest()

async def create(req, actor, key):
    key = (key or "").strip()
    if not key or len(key)>200:
        raise AppError(400,"MISSING_IDEMPOTENCY_KEY","Provide an Idempotency-Key header of 1–200 characters")
    scope = f"{actor.id}:{key}"
    digest = request_digest(req)
    async with get_db().acquire() as conn:
        async with conn.transaction():
            await idem.lock_key(conn,scope)
            old = await idem.find_key(conn,scope)
            if old:
                legacy_payload = req.model_dump(mode="json")
                legacy_payload["total"] = float(req.total)
                legacy_digest = hashlib.sha256(json.dumps(legacy_payload, separators=(",",":")).encode()).hexdigest()
                if old["request_hash"] not in {digest, legacy_digest}:
                    raise AppError(409,"IDEMPOTENCY_CONFLICT","Key reused with different payload")
                return old["status_code"],json.loads(old["response_body"])
            if actor.id==req.restaurant_id:raise forbidden()
            await users.lock_active_accounts(conn,{actor.id:actor.role,req.restaurant_id:'restaurant'})
            customer = await users.get_user(conn,actor.id)
            restaurant = await users.get_user(conn,req.restaurant_id)
            if not customer or customer["role"]!=actor.role:
                raise forbidden()
            if not restaurant or restaurant["role"]!="restaurant":
                raise AppError(404,"RESTAURANT_NOT_FOUND","Restaurant not found")
            oid=uuid4()
            await orders.insert_order(conn,oid,actor.id,req)
            body={"id":str(oid),"status":"PLACED","total":float(req.total)}
            await idem.save_key(conn,scope,digest,201,body)
            return 201,body

async def get_record(order_id, actor):
    async with get_db().acquire() as conn:
        row=await orders.find_order(conn,order_id)
    if not row:
        raise not_found()
    if not can_read(row,actor):
        raise forbidden()
    return row

async def get(order_id, actor):
    return serialize_order(await get_record(order_id,actor))

async def list_orders(actor,limit,offset):
    async with get_db().acquire() as conn:
        rows=await orders.actor_orders(conn,actor,limit,offset)
    return {"orders":[serialize_order(row) for row in rows],"limit":limit,"offset":offset}

def validate_transition(row,actor,target):
    if target not in NEXT.get(row["status"],set()):
        raise AppError(409,"INVALID_TRANSITION",f"{row['status']} -> {target} not allowed")
    if actor.role=="restaurant":
        if row["restaurant_id"]!=actor.id or target not in {"ACCEPTED","READY","CANCELLED"}:
            raise forbidden()
    elif actor.role=="rider":
        if row["rider_id"]!=actor.id or target not in {"PICKED_UP","DELIVERED"}:
            raise forbidden()
    elif actor.role=="customer":
        if row["customer_id"]!=actor.id or row["status"]!="PLACED" or target!="CANCELLED":raise forbidden()
    elif actor.role!="admin":
        raise forbidden()
    if target=="ACCEPTED" and row["payment_status"]!="PAID":
        raise AppError(409,"PAYMENT_REQUIRED","Order must be PAID before ACCEPTED")
    if target=="PICKED_UP" and row["rider_id"] is None:
        raise AppError(409,"RIDER_REQUIRED","An assigned rider is required")

async def change_status(order_id, req, actor):
    target=req.status.value
    async with get_db().acquire() as conn:
        async with conn.transaction():
            row=await orders.find_order(conn,order_id,lock=True)
            if not row:
                raise not_found()
            if not can_read(row,actor):
                raise forbidden()
            validate_transition(row,actor,target)
            await orders.set_status(conn,order_id,target,req.reason if target=="CANCELLED" else None)
            if target=="CANCELLED":
                await offers.reject_pending(conn,order_id)
    await publish(order_id,{"type":"status","status":target})
    if target=="READY":
        await queue_dispatch(order_id)
    return {"id":str(order_id),"status":target}
