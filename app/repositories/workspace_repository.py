async def restaurant_queue(conn,restaurant_id,limit,offset):
    return await conn.fetch("""SELECT o.*,coalesce(u.display_name,'Customer '||left(u.id::text,8)) AS customer_name
        FROM orders o JOIN users u ON u.id=o.customer_id
        WHERE o.restaurant_id=$1 AND o.status IN ('PLACED','ACCEPTED','READY')
        ORDER BY o.created_at,o.id LIMIT $2 OFFSET $3""",restaurant_id,limit,offset)

async def rider_jobs(conn,rider_id,limit,offset):
    return await conn.fetch("""SELECT o.*,coalesce(u.display_name,'Restaurant '||left(u.id::text,8)) AS restaurant_name
        FROM orders o JOIN users u ON u.id=o.restaurant_id
        WHERE o.rider_id=$1 AND o.status IN ('READY','PICKED_UP')
        ORDER BY o.created_at,o.id LIMIT $2 OFFSET $3""",rider_id,limit,offset)
