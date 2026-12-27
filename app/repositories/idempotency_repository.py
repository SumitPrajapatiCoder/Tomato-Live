import json

async def lock_key(conn, scope):
    # Transaction-scoped advisory lock serializes same-key requests across API processes.
    await conn.execute("SELECT pg_advisory_xact_lock(hashtextextended($1, 0))", scope)

async def find_key(conn, scope):
    return await conn.fetchrow("SELECT request_hash,status_code,response_body FROM idempotency_keys WHERE scope_key=$1", scope)

async def save_key(conn, scope, digest, status, body):
    await conn.execute("INSERT INTO idempotency_keys(scope_key,request_hash,status_code,response_body) VALUES($1,$2,$3,$4::jsonb)",
        scope, digest, status, json.dumps(body))
