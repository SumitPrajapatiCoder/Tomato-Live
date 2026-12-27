from fastapi import Depends
from uuid import UUID
from app.middleware.auth import require_roles
from app.core.security import Actor
from app.schemas.rider_schema import LocationReq
from app.services import rider_service,dispatch_service

async def update_location(rider_id:UUID,req:LocationReq,actor:Actor=Depends(require_roles("rider","admin"))):
    return await rider_service.location(rider_id,req,actor)

async def list_offers(rider_id:UUID,actor:Actor=Depends(require_roles("rider","admin"))):
    return await dispatch_service.list_offers(rider_id,actor)

async def accept_offer(rider_id:UUID,offer_id:UUID,actor:Actor=Depends(require_roles("rider","admin"))):
    return await dispatch_service.accept_offer(rider_id,offer_id,actor)
