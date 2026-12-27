from uuid import UUID
from fastapi import Depends
from app.middleware.auth import require_roles
from app.core.security import Actor
from app.services import bonus_service as service
async def plan(rider_id:UUID,actor:Actor=Depends(require_roles("rider","admin"))):return await service.route_plan(rider_id,actor)
async def zones(actor:Actor=Depends(require_roles("admin"))):return await service.pressure_dashboard()
