from uuid import UUID
from fastapi import Depends,Query
from app.core.security import Actor
from app.middleware.auth import require_auth,require_roles
from app.schemas.ops_schema import AccountAction,CategoryReq,ReviewReq
from app.services import ops_service as s
async def moderate(user_id:UUID,req:AccountAction,actor:Actor=Depends(require_roles("admin"))):return await s.moderate(actor,user_id,req)
async def new_category(req:CategoryReq,actor:Actor=Depends(require_roles("restaurant"))):return await s.add_category(actor,req)
async def delete_item(item_id:UUID,actor:Actor=Depends(require_roles("restaurant"))):return await s.delete_item(actor,item_id)
async def categories(actor:Actor=Depends(require_auth)):return await s.public_categories()
async def review(order_id:UUID,req:ReviewReq,actor:Actor=Depends(require_roles("customer"))):return await s.submit_review(actor,order_id,req)
async def get_review(order_id:UUID,actor:Actor=Depends(require_auth)):return await s.get_review(actor,order_id)
async def reviews(actor:Actor=Depends(require_auth),limit:int=Query(20,ge=1,le=100),offset:int=Query(0,ge=0)):return await s.list_reviews(actor,limit,offset)
