from fastapi import Depends,Request,Query
from app.middleware.auth import require_auth
from app.core.security import Actor
from app.schemas.auth_schema import RegisterReq,LoginReq
from app.services import account_service

async def register(body:RegisterReq,request:Request):
    return await account_service.register(body,request.client.host if request.client else "unknown")

async def login(body:LoginReq,request:Request):
    return await account_service.login(body,request.client.host if request.client else "unknown")

async def me(actor:Actor=Depends(require_auth)):
    return await account_service.me(actor)

async def restaurants(actor:Actor=Depends(require_auth),limit:int=Query(100,ge=1,le=100),offset:int=Query(0,ge=0)):
    return await account_service.list_restaurants(limit,offset)
