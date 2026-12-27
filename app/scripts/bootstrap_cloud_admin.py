"""Operator-only startup command for a fresh EVALUATION database.
No HTTP provisioning endpoint, promotion, password reset or embedded credentials.
"""
import asyncio
import os
from types import SimpleNamespace
from uuid import uuid4
import asyncpg
from pydantic import ValidationError
from app.config.settings import settings
from app.schemas.auth_schema import RegisterReq
from app.core.passwords import hash_password
from app.repositories.account_repository import by_email,insert_account

async def provision(conn,validated):
    existing=await by_email(conn,validated.email)
    if existing:
        if existing["role"]=="admin" and existing["account_state"]=="ACTIVE":
            return False
        raise RuntimeError("Bootstrap email already exists; no account was changed")
    digest=await asyncio.to_thread(hash_password,validated.password.get_secret_value())
    req=SimpleNamespace(name=validated.name,email=validated.email,role="admin")
    row=await insert_account(conn,uuid4(),req,digest,1)
    if not row:
        raise RuntimeError("Bootstrap account conflict; no account was changed")
    return True

async def run():
    if not settings.evaluation_environment:raise SystemExit("Bootstrap is restricted to evaluation mode")
    try:
        validated=RegisterReq(name=os.environ["BOOTSTRAP_ADMIN_NAME"],
            email=os.environ["BOOTSTRAP_ADMIN_EMAIL"],password=os.environ["BOOTSTRAP_ADMIN_PASSWORD"],role="customer")
    except (ValidationError,KeyError):
        raise SystemExit("Invalid bootstrap configuration; require valid name, email and 10-128 character password") from None
    conn=await asyncpg.connect(settings.database_url,command_timeout=30)
    try:
        async with conn.transaction():
            await conn.execute("SELECT pg_advisory_xact_lock(hashtextextended('tomato-cloud-bootstrap',0))")
            created=await provision(conn,validated)
        print("Evaluation administrator created" if created else "Evaluation administrator already exists; unchanged")
    finally:await conn.close()

if __name__=="__main__":asyncio.run(run())
