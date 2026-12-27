import asyncio
import hashlib
import time
from uuid import uuid4
from app.config.db_config import get_db
from app.config.redis_config import get_redis
from app.config.settings import settings
from app.core.errors import AppError, forbidden
from app.core.passwords import hash_password,verify_password
from app.core.security import issue_token
from app.repositories import account_repository as repo

# Unknown accounts use an equally expensive dummy password calculation.
_DUMMY_HASH="scrypt-v1$AAAAAAAAAAAAAAAAAAAAAA==$AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA="

async def throttle(ip,action,maximum):
    bucket=int(time.time()//60)
    key="auth:rate:"+action+":"+hashlib.sha256(ip.encode()).hexdigest()+":"+str(bucket)
    count=await get_redis().eval("local n=redis.call('INCR',KEYS[1]); if n==1 then redis.call('EXPIRE',KEYS[1],120) end; return n",1,key)
    if count>maximum:
        raise AppError(429,"RATE_LIMITED","Too many attempts. Try again in one minute.")

def user_profile(row):
    return {"id":str(row["id"]),"role":row["role"],"name":row["display_name"] or row["role"].capitalize()+" "+str(row["id"])[:8],
            "email":row["email"],"capacity":row["capacity"]}

def auth_response(row):
    return {"token":issue_token(row["id"],row["role"],row["capacity"],row["token_version"]),"user":user_profile(row)}

async def register(req,ip):
    await throttle(ip,"register",12)
    digest=await asyncio.to_thread(hash_password,req.password.get_secret_value())
    capacity=2 if req.role=="rider" else 1
    async with get_db().acquire() as conn:
        row=await repo.insert_account(conn,uuid4(),req,digest,capacity)
    if not row:
        raise AppError(409,"ACCOUNT_EXISTS","An account with that email already exists")
    return auth_response(row)

async def login(req,ip):
    await throttle(ip,"login",15)
    async with get_db().acquire() as conn:
        row=await repo.by_email(conn,req.email)
    encoded=row["password_hash"] if row and row["password_hash"] else _DUMMY_HASH
    valid=await asyncio.to_thread(verify_password,req.password.get_secret_value(),encoded)
    if not row or not row["password_hash"] or not valid:
        raise AppError(401,"INVALID_CREDENTIALS","Incorrect email or password")
    if row['account_state']!='ACTIVE':raise AppError(403,'ACCOUNT_DISABLED','Account is blocked or deleted')
    return auth_response(row)

async def me(actor):
    async with get_db().acquire() as conn:
        row=await repo.profile(conn,actor.id)
    if not row or row["role"]!=actor.role:
        raise forbidden()
    return user_profile(row)

async def list_restaurants(limit,offset):
    async with get_db().acquire() as conn:
        rows=await repo.restaurants(conn,limit,offset,settings.local_environment and settings.enable_eval_hooks)
    return {"restaurants":[{"id":str(row["id"]),"name":row["display_name"] or "Test restaurant "+str(row["id"])[:8]} for row in rows],"limit":limit,"offset":offset}
