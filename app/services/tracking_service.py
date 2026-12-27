import json,time
from app.config.redis_config import get_redis
from app.services.order_service import get_record
from app.services.support_service import delivery_snapshot
from app.middleware.auth import validate_actor
from app.core.errors import AppError
async def prepare(order_id,actor):
    row=await get_record(order_id,actor)
    return {"type":"snapshot",**await delivery_snapshot(row)}
async def stream(order_id,actor,initial,request):
    channel=f"track:{order_id}"
    pubsub=get_redis().pubsub()
    try:
        await pubsub.subscribe(channel)
        if actor:await validate_actor(actor)
        snapshot=await prepare(order_id,actor)
        yield "data: "+json.dumps(snapshot)+"\n\n"
        last=time.monotonic()
        while not await request.is_disconnected():
            msg=await pubsub.get_message(ignore_subscribe_messages=True,timeout=5)
            if actor:await validate_actor(actor)
            if msg and msg.get("data"):
                await get_record(order_id,actor)
                event=json.loads(msg["data"])
                yield "data: "+json.dumps(event)+"\n\n"
                if event.get("type") in {"status","assignment","payment"}:
                    yield "data: "+json.dumps(await prepare(order_id,actor))+"\n\n"
                    last=time.monotonic()
            if time.monotonic()-last>=5:
                yield "data: "+json.dumps(await prepare(order_id,actor))+"\n\n"
                last=time.monotonic()
    except AppError:
        # No more private data after account or ownership revocation.
        yield 'data: {"type":"access_revoked"}\n\n'
    finally:await pubsub.aclose()
