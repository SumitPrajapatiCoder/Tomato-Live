from typing import Literal
from uuid import UUID
from fastapi import Depends,Query
from app.core.security import Actor
from app.middleware.auth import require_roles
from app.services import admin_service

admin_auth=require_roles("admin")

async def summary(actor:Actor=Depends(admin_auth)):
    return await admin_service.summary(actor)

async def list_users(role:Literal["customer","restaurant","rider"],actor:Actor=Depends(admin_auth),
                     search:str=Query("",max_length=150),limit:int=Query(20,ge=1,le=100),offset:int=Query(0,ge=0)):
    return await admin_service.users(actor,role,search,limit,offset)

async def user_detail(user_id:UUID,actor:Actor=Depends(admin_auth)):
    return await admin_service.user_detail(actor,user_id)
