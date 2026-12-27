from uuid import UUID
from app.core.errors import not_found, forbidden

async def create_user(conn, user_id: UUID, role: str, capacity: int):
    await conn.execute("INSERT INTO users(id,role,capacity) VALUES($1,$2,$3)", user_id, role, capacity)

async def get_user(conn, user_id: UUID):
    return await conn.fetchrow("SELECT id,role,capacity,account_state,token_version FROM users WHERE id=$1", user_id)

async def require_rider(conn, rider_id: UUID, lock=False):
    sql = "SELECT id,role,capacity,account_state,token_version FROM users WHERE id=$1" + (" FOR UPDATE" if lock else "")
    user = await conn.fetchrow(sql, rider_id)
    if not user:
        raise not_found("Rider")
    if user["role"] != "rider" or user["account_state"]!="ACTIVE":
        raise forbidden()
    return user

async def lock_active_accounts(conn,expected):
    # Share-lock accounts in deterministic UUID order, preventing concurrent moderation
    # from disabling an actor while an order referencing them is being created.
    rows=await conn.fetch("SELECT id,role,account_state FROM users WHERE id=ANY($1::uuid[]) ORDER BY id FOR SHARE",list(expected))
    found={r["id"]:r for r in rows}
    for uid,role in expected.items():
        if uid not in found or found[uid]["role"]!=role or found[uid]["account_state"]!="ACTIVE":
            raise forbidden()
