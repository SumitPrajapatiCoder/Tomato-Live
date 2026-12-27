"""Create a local administrator using the configured PostgreSQL database.

This is an operator-only CLI, not an HTTP endpoint. Password is read without echo.
Existing emails are never promoted or overwritten.
"""
import asyncio
from getpass import getpass
from types import SimpleNamespace
from uuid import uuid4
from pydantic import ValidationError
from app.config.db_config import init_db,close_db,get_db
from app.config.settings import settings
from app.core.passwords import hash_password
from app.schemas.auth_schema import RegisterReq
from app.repositories.account_repository import insert_account

async def create(req,password):
    try:
        await init_db()
        digest=await asyncio.to_thread(hash_password,password)
        async with get_db().acquire() as conn:
            row=await insert_account(conn,uuid4(),req,digest,1)
        if not row:
            raise RuntimeError("That email is already registered. Choose a unique administrator email; existing accounts are not changed.")
        print("Administrator created successfully:",row["email"])
        print("Sign in using this email and your chosen password.")
    finally:
        await close_db()

def main():
    if not settings.local_environment:
        raise SystemExit("This CLI is for the local development database. Provision production admins through your approved identity system.")
    name=input("Administrator name: ").strip()
    email=input("Administrator email: ").strip()
    password=getpass("Choose a password (10-128 characters): ")
    confirm=getpass("Confirm password: ")
    if password!=confirm:
        raise SystemExit("Passwords did not match. No account created.")
    try:
        # Reuse registration validation, but never allow admin role in public registration.
        validated=RegisterReq(name=name,email=email,password=password,role="customer")
    except ValidationError as exc:
        raise SystemExit("; ".join(e["msg"] for e in exc.errors(include_input=False))) from None
    req=SimpleNamespace(name=validated.name,email=validated.email,role="admin")
    try:
        asyncio.run(create(req,password))
    except RuntimeError as exc:
        raise SystemExit(str(exc)) from None

if __name__=="__main__":
    main()
