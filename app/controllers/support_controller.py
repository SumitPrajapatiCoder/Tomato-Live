from fastapi import Depends
from app.core.security import Actor
from app.middleware.auth import require_auth
from app.schemas.support_schema import SupportReq
from app.services import support_service

async def ask_support(req:SupportReq,actor:Actor=Depends(require_auth)):
    return await support_service.ask(req,actor)
