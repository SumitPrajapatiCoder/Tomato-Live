import hashlib,hmac,json,time
from uuid import uuid4
from decimal import Decimal
from asyncpg import UniqueViolationError
from app.config.db_config import get_db
from app.config.settings import settings
from app.core.errors import AppError,forbidden,not_found
from app.repositories import catalog_repository as repo,order_repository as orders,idempotency_repository as idem,ops_repository as ops,user_repository as users
from app.schemas.catalog_schema import MenuReq
from app.schemas.order_schema import CreateOrderReq
from app.services import order_service,payment_service
def item_json(r):
    d={"id":str(r["id"]),"restaurant_id":str(r["restaurant_id"]),"name":r["name"],"description":r["description"],"category":r["category"],"price":float(r["price"]),"image_url":r["image_url"],"available":r["available"]}
    if "restaurant_name" in r:
        d.update(restaurant_name=r["restaurant_name"],pickup_address=r["pickup_address"])
    return d
def shop_json(r):
    return None if not r else {"pickup_address":r["pickup_address"],"pickup_lat":r["pickup_lat"],"pickup_lng":r["pickup_lng"]}
async def ensure_role(conn,actor,role):
    if actor.role!=role or await conn.fetchval("SELECT role FROM users WHERE id=$1 AND account_state='ACTIVE'",actor.id)!=role:
        raise forbidden()
async def own_menu(actor):
    async with get_db().acquire() as conn:
        await ensure_role(conn,actor,"restaurant")
        return {"shop":shop_json(await repo.shop(conn,actor.id)),"items":[item_json(r) for r in await repo.own_menu(conn,actor.id)],"categories":[r["name"] for r in await ops.categories(conn,actor.id)],"demo_enabled":settings.ui_demos_enabled}
async def save_shop(actor,req):
    async with get_db().acquire() as conn:
        await ensure_role(conn,actor,"restaurant")
        return shop_json(await repo.save_shop(conn,actor.id,req))
async def save_item(actor,req,item_id=None):
    async with get_db().acquire() as conn:
        await ensure_role(conn,actor,"restaurant")
        canonical=await ops.category(conn,actor.id,req.category)
        if not canonical:raise AppError(422,'CATEGORY_REQUIRED','Create this category first')
        req=req.model_copy(update={'category':canonical})
        try:
            row=await repo.update_item(conn,actor.id,item_id,req) if item_id else await repo.insert_item(conn,actor.id,uuid4(),req)
        except UniqueViolationError:
            raise AppError(409,"DUPLICATE_ITEM","A dish with this name already exists")
        if not row:
            if item_id:raise not_found("Menu item")
            raise AppError(409,"DUPLICATE_ITEM","A dish with this name already exists")
        return item_json(row)
DEMO_MENU=[
 ("Margherita Pizza","Pizza","Tomato, mozzarella and basil",249),
 ("Aloo Tikki Burger","Burgers","Crispy potato patty and fresh salad",129),
 ("Paneer Biryani","Biryani","Fragrant basmati rice with paneer",219),
 ("Paneer Butter Masala","Indian","Paneer in a creamy tomato gravy",229),
 ("Masala Fries","Snacks","Crispy fries tossed with spices",99),
 ("Chocolate Brownie","Desserts","Rich chocolate dessert",119),
]
async def seed(actor):
    if not (settings.ui_demos_enabled):raise not_found("Feature")
    async with get_db().acquire() as conn:
        async with conn.transaction():
            await ensure_role(conn,actor,"restaurant")
            if not await repo.shop(conn,actor.id):raise AppError(409,"SHOP_REQUIRED","Save your restaurant pickup location first")
            count=0
            for name,cat,desc,price in DEMO_MENU:
                await ops.add_category(conn,actor.id,cat)
                row=await repo.insert_item(conn,actor.id,uuid4(),MenuReq(name=name,category=cat,description=desc,price=Decimal(price)))
                count+=bool(row)
            return {"added":count}
async def list_catalog(search,category,limit,offset):
    async with get_db().acquire() as conn:
        rows=await repo.catalog(conn,search.strip(),category,limit,offset)
        return {"items":[item_json(r) for r in rows],"limit":limit,"offset":offset}
def priced_lines(req,rows):
    by_id={r["id"]:r for r in rows}
    lines=[]
    for line in req.items:
        row=by_id.get(line.item_id)
        if not row or not row["available"]:raise AppError(409,"ITEM_UNAVAILABLE","A cart item is no longer available from this restaurant")
        lines.append((row,line.quantity))
    total=sum((r["price"]*q for r,q in lines),Decimal("0"))
    if total!=req.expected_total:raise AppError(409,"PRICE_CHANGED","Menu prices changed. Refresh the catalog and rebuild your cart")
    return lines,total
def checkout_digest(req):
    payload=req.model_dump(mode="json")
    payload["expected_total"]=format(req.expected_total.quantize(Decimal(".01")),"f")
    payload["items"]=sorted(payload["items"],key=lambda x:x["item_id"])
    return hashlib.sha256(("catalog:"+json.dumps(payload,sort_keys=True,separators=(",",":"))).encode()).hexdigest()
async def checkout(actor,req,key):
    key=(key or "").strip()
    if not key or len(key)>200:raise AppError(400,"MISSING_IDEMPOTENCY_KEY","Provide an Idempotency-Key")
    scope=f"{actor.id}:{key}"
    digest=checkout_digest(req)
    async with get_db().acquire() as conn:
        async with conn.transaction():
            await ensure_role(conn,actor,"customer")
            await idem.lock_key(conn,scope)
            old=await idem.find_key(conn,scope)
            if old:
                if old["request_hash"]!=digest:raise AppError(409,"IDEMPOTENCY_CONFLICT","Key already used with another order")
                return old["status_code"],json.loads(old["response_body"])
            if actor.id==req.restaurant_id:raise forbidden()
            await users.lock_active_accounts(conn,{actor.id:'customer',req.restaurant_id:'restaurant'})
            shop=await repo.shop(conn,req.restaurant_id,lock=True)
            if not shop:raise AppError(404,"RESTAURANT_NOT_FOUND","Restaurant pickup not configured")
            rows=await repo.lock_items(conn,req.restaurant_id,[i.item_id for i in req.items])
            lines,total=priced_lines(req,rows)
            order_req=CreateOrderReq(restaurant_id=req.restaurant_id,total=total,pickup_lat=shop["pickup_lat"],pickup_lng=shop["pickup_lng"],drop_lat=req.drop_lat,drop_lng=req.drop_lng)
            oid=uuid4()
            await orders.insert_order(conn,oid,actor.id,order_req)
            await repo.save_lines(conn,oid,lines,req.delivery_address)
            body={"id":str(oid),"status":"PLACED","total":float(total)}
            await idem.save_key(conn,scope,digest,201,body)
            return 201,body
async def order_items(actor,oid):
    async with get_db().acquire() as conn:
        row=await orders.find_order(conn,oid)
        if not row:raise not_found()
        if not order_service.can_read(row,actor):raise forbidden()
        lines=await repo.order_lines(conn,oid)
        return {"items":[{"id":str(r["menu_item_id"]),"name":r["item_name"],"quantity":r["quantity"],"unit_price":float(r["unit_price"]),"subtotal":float(r["unit_price"]*r["quantity"])} for r in lines],
            "delivery_address":row["delivery_address"],"demo_payment_enabled":actor.role=="customer" and bool(lines) and settings.ui_demos_enabled}
async def demo_pay(actor,oid):
    if not (settings.ui_demos_enabled):raise not_found("Feature")
    row=await order_service.get_record(oid,actor)
    if actor.role!="customer":raise forbidden()
    if row["payment_status"]=="PAID":return {"status":"already_paid"}
    async with get_db().acquire() as conn:
        if not await repo.order_lines(conn,oid):raise AppError(409,"CATALOG_ORDER_REQUIRED","Demo payment is for catalog orders only")
    raw=json.dumps({"id":"demo-catalog-"+str(oid),"type":"payment.succeeded","data":{"order_id":str(oid),"amount":str(row["total"])}}).encode()
    ts=int(time.time())
    sig=hmac.new(settings.webhook_secret.encode(),str(ts).encode()+b"."+raw,hashlib.sha256).hexdigest()
    return await payment_service.handle(raw,f"t={ts},v1={sig}")
