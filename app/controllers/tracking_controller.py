from fastapi import Depends,Request
from fastapi.responses import StreamingResponse
from uuid import UUID
from app.core.security import Actor
from app.middleware.auth import tracking_auth
from app.services import tracking_service

async def track_order(order_id:UUID,request:Request,actor:Actor|None=Depends(tracking_auth)):
    initial=await tracking_service.prepare(order_id,actor)
    return StreamingResponse(tracking_service.stream(order_id,actor,initial,request),
        media_type="text/event-stream",headers={"Cache-Control":"no-cache","X-Accel-Buffering":"no"})
