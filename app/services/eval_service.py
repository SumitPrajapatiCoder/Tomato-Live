from uuid import uuid4
from app.config.db_config import get_db
from app.config.redis_config import get_redis
from app.config.settings import settings
from app.core.errors import AppError
from app.core.security import issue_token
from app.repositories.user_repository import create_user

async def create_actors(req):
    if not (settings.local_environment or settings.evaluation_environment) or not settings.enable_eval_hooks:
        raise AppError(404,"NOT_FOUND","Eval hooks disabled")
    result={"riders":[],"restaurants":[],"customers":[]}
    async with get_db().acquire() as conn:
        async with conn.transaction():
            for role,amount,capacity in [("rider",req.riders,req.rider_capacity),("restaurant",req.restaurants,1),("customer",req.customers,1)]:
                for _ in range(amount):
                    uid=uuid4()
                    await create_user(conn,uid,role,capacity)
                    actor={"id":str(uid),"token":issue_token(uid,role,capacity)}
                    if role=="rider":
                        actor["capacity"]=capacity
                    result[role+"s"].append(actor)
    redis=get_redis()
    if result["riders"]:
        async with redis.pipeline(transaction=True) as pipe:
            for rider in result["riders"]:
                rid=rider["id"]
                pipe.geoadd("riders:geo",(req.near.lng,req.near.lat,rid))
                pipe.set(f"rider:last_seen:{rid}","online",ex=settings.rider_offline_seconds)
            await pipe.execute()
    return result
