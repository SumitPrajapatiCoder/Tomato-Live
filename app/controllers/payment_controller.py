from fastapi import Request
from app.services import payment_service

async def webhook(request: Request):
    return await payment_service.handle(await request.body(),request.headers.get("X-Signature"))
