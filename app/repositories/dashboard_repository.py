async def counts(conn,actor):
    query="""SELECT COUNT(*) AS total,
        COUNT(*) FILTER(WHERE status IN ('PLACED','ACCEPTED','READY','PICKED_UP')) AS active,
        COUNT(*) FILTER(WHERE status='DELIVERED') AS delivered,
        COUNT(*) FILTER(WHERE status='CANCELLED') AS cancelled,
        COUNT(*) FILTER(WHERE payment_status='PAID') AS paid
        FROM orders"""
    if actor.role=="admin":
        return await conn.fetchrow(query)
    field={"customer":"customer_id","restaurant":"restaurant_id","rider":"rider_id"}[actor.role]
    return await conn.fetchrow(query+" WHERE "+field+"=$1",actor.id)
