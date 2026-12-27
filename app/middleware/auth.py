import time
from fastapi import Depends
from fastapi.security import HTTPBearer,HTTPAuthorizationCredentials
from app.config.settings import settings
from app.config.db_config import get_db
from app.core.errors import AppError,forbidden
from app.core.security import Actor,decode_token
bearer=HTTPBearer(auto_error=False)
async def validate_actor(actor):
    if actor.expires_at is not None and actor.expires_at<=time.time():
        raise AppError(401,"INVALID_TOKEN","Token expired")
    async with get_db().acquire() as conn:
        row=await conn.fetchrow("SELECT role,account_state,token_version FROM users WHERE id=$1",actor.id)
    if not row or row["role"]!=actor.role:
        raise forbidden()
    if row["account_state"]!="ACTIVE":
        raise AppError(403,"ACCOUNT_DISABLED","Account is blocked or deleted")
    if row["token_version"]!=actor.version:
        raise AppError(401,"TOKEN_REVOKED","Session revoked. Sign in again")
    return actor
async def require_auth(credentials:HTTPAuthorizationCredentials|None=Depends(bearer))->Actor:
    if not credentials:raise AppError(401,"UNAUTHORIZED","Missing bearer token")
    return await validate_actor(decode_token(credentials.credentials))
def require_roles(*roles: str):
    async def dependency(actor:Actor=Depends(require_auth))->Actor:
        if actor.role not in roles:raise forbidden()
        return actor
    return dependency
async def tracking_auth(credentials:HTTPAuthorizationCredentials|None=Depends(bearer))->Actor|None:
    if credentials:return await require_auth(credentials)
    raise AppError(401,"UNAUTHORIZED","Bearer token required")
