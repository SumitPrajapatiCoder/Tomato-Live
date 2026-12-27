from fastapi import Depends,Query
from app.core.security import Actor
from app.middleware.auth import require_roles
from app.services import workspace_service

async def restaurant_queue(actor:Actor=Depends(require_roles("restaurant")),limit:int=Query(100,ge=1,le=100),offset:int=Query(0,ge=0)):
    return await workspace_service.restaurant_queue(actor,limit,offset)

async def rider_jobs(actor:Actor=Depends(require_roles("rider")),limit:int=Query(100,ge=1,le=100),offset:int=Query(0,ge=0)):
    return await workspace_service.rider_jobs(actor,limit,offset)
