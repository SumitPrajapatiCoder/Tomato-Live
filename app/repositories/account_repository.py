async def insert_account(conn,user_id,req,digest,capacity):
    return await conn.fetchrow("""INSERT INTO users(id,role,capacity,display_name,email,password_hash)
        VALUES($1,$2,$3,$4,$5,$6) ON CONFLICT DO NOTHING
        RETURNING id,role,capacity,display_name,email,account_state,token_version""",user_id,req.role,capacity,req.name,req.email,digest)

async def by_email(conn,email):
    return await conn.fetchrow("""SELECT id,role,capacity,display_name,email,password_hash,account_state,token_version
        FROM users WHERE LOWER(email)=$1""",email)

async def profile(conn,user_id):
    return await conn.fetchrow("SELECT id,role,capacity,display_name,email,account_state,token_version FROM users WHERE id=$1",user_id)

async def restaurants(conn,limit,offset,include_eval):
    return await conn.fetch("""SELECT id,display_name FROM users WHERE role='restaurant' AND account_state='ACTIVE'
        AND ($3::boolean OR email IS NOT NULL) ORDER BY display_name NULLS LAST,id LIMIT $1 OFFSET $2""",limit,offset,include_eval)
