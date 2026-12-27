"""Apply migrations to a new/existing configured DB. Existing scripts are idempotent."""
import asyncio,hashlib
from pathlib import Path
import asyncpg
from app.config.settings import settings
async def run():
    conn=await asyncpg.connect(settings.database_url,command_timeout=60)
    try:
        await conn.execute("SELECT pg_advisory_lock(hashtextextended('tomato-schema',0))")
        await conn.execute("CREATE TABLE IF NOT EXISTS schema_migrations(name TEXT PRIMARY KEY,sha256 TEXT NOT NULL,applied_at TIMESTAMPTZ NOT NULL DEFAULT NOW())")
        for path in sorted((Path(__file__).resolve().parents[2]/"migrations").glob("*.sql")):
            source=path.read_text(encoding="utf-8-sig")
            digest=hashlib.sha256(source.encode()).hexdigest()
            prior=await conn.fetchval("SELECT sha256 FROM schema_migrations WHERE name=$1",path.name)
            if prior:
                if prior!=digest:raise RuntimeError("Applied migration edited: "+path.name)
                continue
            # Embedded BEGIN/COMMIT are removed because journal and migration share one transaction.
            lines=[l for l in source.splitlines() if l.strip().upper() not in {"BEGIN;","COMMIT;"}]
            async with conn.transaction():
                await conn.execute("\n".join(lines))
                await conn.execute("INSERT INTO schema_migrations(name,sha256) VALUES($1,$2)",path.name,digest)
            print("Applied",path.name)
    finally:await conn.close()
if __name__=="__main__":asyncio.run(run())
