async def get_offer(conn, offer_id, lock=False):
    sql = "SELECT *,(expires_at>clock_timestamp() AND EXISTS (SELECT 1 FROM users u WHERE u.id=dispatch_offers.rider_id AND u.account_state='ACTIVE' AND (u.state_changed_at IS NULL OR dispatch_offers.created_at>=u.state_changed_at))) AS valid FROM dispatch_offers WHERE id=$1" + (" FOR UPDATE" if lock else "")
    return await conn.fetchrow(sql, offer_id)

async def pending_for_rider(conn, rider_id):
    return await conn.fetch("""SELECT id,order_id,expires_at FROM dispatch_offers
        WHERE rider_id=$1 AND status='PENDING' AND expires_at>clock_timestamp() AND EXISTS (SELECT 1 FROM users u WHERE u.id=dispatch_offers.rider_id AND u.account_state='ACTIVE' AND (u.state_changed_at IS NULL OR dispatch_offers.created_at>=u.state_changed_at)) ORDER BY created_at""", rider_id)

async def pending_for_order(conn, order_id):
    return await conn.fetchval("SELECT EXISTS(SELECT 1 FROM dispatch_offers WHERE order_id=$1 AND status='PENDING' AND expires_at>clock_timestamp() AND EXISTS (SELECT 1 FROM users u WHERE u.id=dispatch_offers.rider_id AND u.account_state='ACTIVE' AND (u.state_changed_at IS NULL OR dispatch_offers.created_at>=u.state_changed_at)))", order_id)

async def expire_for_order(conn, order_id):
    await conn.execute("UPDATE dispatch_offers SET status='EXPIRED' WHERE order_id=$1 AND status='PENDING' AND (expires_at<=clock_timestamp() OR NOT EXISTS (SELECT 1 FROM users u WHERE u.id=dispatch_offers.rider_id AND u.account_state='ACTIVE' AND (u.state_changed_at IS NULL OR dispatch_offers.created_at>=u.state_changed_at)))", order_id)

async def last_offered(conn, order_id):
    return await conn.fetch("SELECT rider_id,MAX(created_at) AS last_at FROM dispatch_offers WHERE order_id=$1 GROUP BY rider_id", order_id)

async def insert_offer(conn, offer_id, order_id, rider_id, ttl):
    await conn.execute("""INSERT INTO dispatch_offers(id,order_id,rider_id,status,expires_at,created_at)
        VALUES($1,$2,$3,'PENDING',clock_timestamp()+$4::int*INTERVAL '1 second',clock_timestamp())""", offer_id, order_id, rider_id, ttl)

async def accept(conn, offer_id, order_id):
    await conn.execute("UPDATE dispatch_offers SET status='ACCEPTED' WHERE id=$1", offer_id)
    await conn.execute("UPDATE dispatch_offers SET status='REJECTED' WHERE order_id=$1 AND id<>$2 AND status='PENDING'", order_id, offer_id)

async def reject_pending(conn, order_id):
    await conn.execute("UPDATE dispatch_offers SET status='REJECTED' WHERE order_id=$1 AND status='PENDING'", order_id)

async def reservation_count(conn,rider_id):
    return await conn.fetchval("SELECT count(*) FROM dispatch_offers WHERE rider_id=$1 AND status='PENDING' AND expires_at>clock_timestamp()",rider_id)

async def still_valid(conn,offer_id):
    return await conn.fetchval("SELECT EXISTS(SELECT 1 FROM dispatch_offers WHERE id=$1 AND status='PENDING' AND expires_at>clock_timestamp() AND EXISTS (SELECT 1 FROM users u WHERE u.id=dispatch_offers.rider_id AND u.account_state='ACTIVE' AND (u.state_changed_at IS NULL OR dispatch_offers.created_at>=u.state_changed_at)))",offer_id)

async def available_candidate_ids(conn,candidates):
    return await conn.fetch("""SELECT u.id FROM users u WHERE u.id=ANY($1::uuid[]) AND u.role='rider' AND u.account_state='ACTIVE'
       AND (SELECT count(*) FROM orders o WHERE o.rider_id=u.id AND o.status IN ('ACCEPTED','READY','PICKED_UP'))
         +(SELECT count(*) FROM dispatch_offers d WHERE d.rider_id=u.id AND d.status='PENDING' AND d.expires_at>clock_timestamp()) < u.capacity""",candidates)

async def lock_candidate(conn,rider_id):
    return await conn.fetchrow("SELECT id,capacity FROM users WHERE id=$1 AND role='rider' AND account_state='ACTIVE' FOR UPDATE SKIP LOCKED",rider_id)
