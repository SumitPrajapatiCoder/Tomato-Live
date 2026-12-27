from uuid import UUID

async def find_order(conn, order_id: UUID, lock=False):
    sql = "SELECT * FROM orders WHERE id=$1" + (" FOR UPDATE" if lock else "")
    return await conn.fetchrow(sql, order_id)

async def insert_order(conn, order_id, customer_id, req):
    await conn.execute("""INSERT INTO orders(id, customer_id, restaurant_id, status, total,
        pickup_lat, pickup_lng, drop_lat, drop_lng) VALUES($1,$2,$3,'PLACED',$4,$5,$6,$7,$8)""",
        order_id, customer_id, req.restaurant_id, req.total, req.pickup_lat, req.pickup_lng, req.drop_lat, req.drop_lng)

async def set_status(conn, order_id, status, reason):
    await conn.execute("UPDATE orders SET status=$1,cancel_reason=COALESCE($2,cancel_reason),updated_at=NOW() WHERE id=$3",
        status, reason, order_id)

async def assign_rider(conn, order_id, rider_id):
    await conn.execute("UPDATE orders SET rider_id=$1,updated_at=NOW() WHERE id=$2", rider_id, order_id)

async def active_count(conn, rider_id):
    return await conn.fetchval("SELECT COUNT(*) FROM orders WHERE rider_id=$1 AND status IN ('ACCEPTED','READY','PICKED_UP')", rider_id)

async def rider_active_orders(conn, rider_id):
    return await conn.fetch("SELECT * FROM orders WHERE rider_id=$1 AND status IN ('READY','PICKED_UP')", rider_id)

async def ready_orders(conn, limit=100):
    return await conn.fetch("""SELECT id FROM orders o WHERE status='READY' AND rider_id IS NULL
        AND NOT EXISTS (SELECT 1 FROM dispatch_offers d JOIN users u ON u.id=d.rider_id WHERE d.order_id=o.id AND d.status='PENDING' AND d.expires_at>clock_timestamp() AND u.account_state='ACTIVE' AND (u.state_changed_at IS NULL OR d.created_at>=u.state_changed_at))
        ORDER BY GREATEST(o.updated_at, COALESCE((SELECT MAX(d.created_at) FROM dispatch_offers d WHERE d.order_id=o.id),o.created_at)),o.id LIMIT $1""", limit)

async def actor_orders(conn, actor, limit, offset):
    clauses = {"customer":"customer_id=$1","restaurant":"restaurant_id=$1","rider":"rider_id=$1"}
    if actor.role == "admin":
        return await conn.fetch("SELECT * FROM orders ORDER BY created_at DESC LIMIT $1 OFFSET $2", limit, offset)
    where = clauses[actor.role]
    return await conn.fetch(f"SELECT * FROM orders WHERE {where} ORDER BY created_at DESC LIMIT $2 OFFSET $3", actor.id, limit, offset)
