from uuid import UUID
from fastapi import Depends,Header,Query
from fastapi.responses import JSONResponse
from app.core.security import Actor
from app.middleware.auth import require_auth,require_roles
from app.schemas.catalog_schema import MenuReq,ShopReq,CheckoutReq
from app.services import catalog_service as s
restaurant=require_roles("restaurant")
customer=require_roles("customer")
async def catalog(search:str=Query("",max_length=150),category:str=Query("",max_length=40),limit:int=Query(48,ge=1,le=100),offset:int=Query(0,ge=0),actor:Actor=Depends(require_auth)):
    return await s.list_catalog(search,category,limit,offset)
async def menu(actor:Actor=Depends(restaurant)):return await s.own_menu(actor)
async def shop(req:ShopReq,actor:Actor=Depends(restaurant)):return await s.save_shop(actor,req)
async def create(req:MenuReq,actor:Actor=Depends(restaurant)):return await s.save_item(actor,req)
async def update(item_id:UUID,req:MenuReq,actor:Actor=Depends(restaurant)):return await s.save_item(actor,req,item_id)
async def seed(actor:Actor=Depends(restaurant)):return await s.seed(actor)
async def checkout(req:CheckoutReq,actor:Actor=Depends(customer),key:str|None=Header(None,alias="Idempotency-Key")):
    status,body=await s.checkout(actor,req,key)
    return JSONResponse(status_code=status,content=body)
async def order_items(order_id:UUID,actor:Actor=Depends(require_auth)):return await s.order_items(actor,order_id)
async def demo_pay(order_id:UUID,actor:Actor=Depends(customer)):return await s.demo_pay(actor,order_id)
