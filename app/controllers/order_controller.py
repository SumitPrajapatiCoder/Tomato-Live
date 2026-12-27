from fastapi import Depends, Header, Query
from fastapi.responses import JSONResponse
from uuid import UUID
from app.middleware.auth import require_auth,require_roles
from app.core.security import Actor
from app.schemas.order_schema import CreateOrderReq,StatusReq
from app.services import order_service

async def create_order(req: CreateOrderReq, actor: Actor=Depends(require_roles("customer","admin")),
                       idempotency_key: str|None=Header(default=None,alias="Idempotency-Key")):
    status,body=await order_service.create(req,actor,idempotency_key)
    return JSONResponse(status_code=status,content=body)

async def get_order(order_id: UUID,actor: Actor=Depends(require_auth)):
    return await order_service.get(order_id,actor)

async def list_orders(actor: Actor=Depends(require_auth),limit:int=Query(50,ge=1,le=100),offset:int=Query(0,ge=0)):
    return await order_service.list_orders(actor,limit,offset)

async def update_order_status(order_id: UUID,req: StatusReq,actor: Actor=Depends(require_roles("customer","restaurant","rider","admin"))):
    return await order_service.change_status(order_id,req,actor)
