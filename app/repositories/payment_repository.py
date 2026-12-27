async def find_event(conn, event_id):
    return await conn.fetchrow("SELECT order_id,amount FROM payment_events WHERE event_id=$1", event_id)

async def insert_event(conn, event_id, order_id, amount):
    return await conn.fetchval("""INSERT INTO payment_events(event_id,order_id,amount) VALUES($1,$2,$3)
        ON CONFLICT DO NOTHING RETURNING event_id""", event_id, order_id, amount)

async def mark_paid(conn, order_id):
    await conn.execute("UPDATE orders SET payment_status='PAID',updated_at=NOW() WHERE id=$1", order_id)
