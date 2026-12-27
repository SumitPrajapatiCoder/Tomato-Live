from fastapi import Depends
from app.middleware.auth import require_auth
from app.core.security import Actor
from app.services.dashboard_service import summary

async def dashboard(actor:Actor=Depends(require_auth)):
    return await summary(actor)
