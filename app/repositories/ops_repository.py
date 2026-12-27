from uuid import uuid4
ORDER_COLUMN={"customer":"customer_id","restaurant":"restaurant_id","rider":"rider_id"}
async def lock_account(conn,uid):
    return await conn.fetchrow("SELECT id,role,account_state,token_version FROM users WHERE id=$1 FOR UPDATE",uid)
async def active_orders(conn,row):
    return await conn.fetchval("SELECT count(*) FROM orders WHERE "+ORDER_COLUMN[row["role"]]+"=$1 AND status IN ('PLACED','ACCEPTED','READY','PICKED_UP')",row["id"])
async def change_state(conn,row,admin,new,reason):
    updated=await conn.fetchrow("UPDATE users SET account_state=$2,token_version=token_version+1,state_changed_at=NOW() WHERE id=$1 RETURNING id,account_state,token_version",row["id"],new)
    await conn.execute("INSERT INTO account_audit(id,target_id,admin_id,previous_state,new_state,reason) VALUES($1,$2,$3,$4,$5,$6)",uuid4(),row["id"],admin,row["account_state"],new,reason)
    return updated
async def audit(conn,uid):
    return await conn.fetch("SELECT id,admin_id,previous_state,new_state,reason,created_at FROM account_audit WHERE target_id=$1 ORDER BY created_at DESC LIMIT 50",uid)
async def categories(conn,uid):
    return await conn.fetch("SELECT id,name FROM menu_categories WHERE restaurant_id=$1 ORDER BY lower(name)",uid)
async def add_category(conn,uid,name):
    return await conn.fetchrow("INSERT INTO menu_categories(id,restaurant_id,name) VALUES($1,$2,$3) ON CONFLICT DO NOTHING RETURNING id,name",uuid4(),uid,name)
async def category(conn,uid,name):
    return await conn.fetchval("SELECT name FROM menu_categories WHERE restaurant_id=$1 AND lower(name)=lower($2)",uid,name)
async def archive_item(conn,uid,item_id):
    return await conn.fetchrow("UPDATE menu_items SET available=false,deleted_at=NOW() WHERE id=$1 AND restaurant_id=$2 AND deleted_at IS NULL RETURNING id",item_id,uid)
async def public_categories(conn):
    return await conn.fetch("""SELECT DISTINCT m.category AS name FROM menu_items m JOIN users u ON u.id=m.restaurant_id
       JOIN restaurant_profiles p ON p.restaurant_id=u.id WHERE u.account_state='ACTIVE' AND m.available AND m.deleted_at IS NULL ORDER BY name""")
async def review(conn,oid):
    return await conn.fetchrow("SELECT * FROM order_reviews WHERE order_id=$1",oid)
async def insert_review(conn,row,req):
    return await conn.fetchrow("""INSERT INTO order_reviews(order_id,customer_id,restaurant_id,rider_id,restaurant_rating,rider_rating,comment)
       VALUES($1,$2,$3,$4,$5,$6,$7) ON CONFLICT DO NOTHING RETURNING *""",row["id"],row["customer_id"],row["restaurant_id"],row["rider_id"],req.restaurant_rating,req.rider_rating,req.comment)
async def reviews(conn,actor,limit,offset):
    column=ORDER_COLUMN.get(actor.role)
    if column:
        return await conn.fetch("SELECT * FROM order_reviews WHERE "+column+"=$1 ORDER BY created_at DESC LIMIT $2 OFFSET $3",actor.id,limit,offset)
    return await conn.fetch("SELECT * FROM order_reviews ORDER BY created_at DESC LIMIT $1 OFFSET $2",limit,offset)
