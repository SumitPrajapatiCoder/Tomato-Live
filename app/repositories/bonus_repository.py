from collections import defaultdict
async def workloads(conn,ids):
    if not ids:return {}
    rows=await conn.fetch("""SELECT o.*,o.rider_id AS candidate_id FROM orders o
      WHERE o.rider_id=ANY($1::uuid[]) AND o.status IN ('READY','PICKED_UP')
      UNION ALL
      SELECT o.*,d.rider_id AS candidate_id FROM dispatch_offers d JOIN orders o ON o.id=d.order_id JOIN users u ON u.id=d.rider_id
      WHERE d.rider_id=ANY($1::uuid[]) AND d.status='PENDING' AND d.expires_at>clock_timestamp()
      AND u.account_state='ACTIVE' AND (u.state_changed_at IS NULL OR d.created_at>=u.state_changed_at)
      AND o.rider_id IS NULL AND o.status='READY'""",ids)
    result=defaultdict(list)
    for row in rows:result[row["candidate_id"]].append(row)
    return dict(result)
async def demand_by_zone(conn,step):
    rows=await conn.fetch("""SELECT floor(o.pickup_lat/$1::double precision)::int AS lat_key,
      floor(o.pickup_lng/$1::double precision)::int AS lng_key, count(*) AS demand
      FROM orders o WHERE o.status='READY' AND o.rider_id IS NULL
      AND NOT EXISTS(SELECT 1 FROM dispatch_offers d JOIN users u ON u.id=d.rider_id
       WHERE d.order_id=o.id AND d.status='PENDING' AND d.expires_at>clock_timestamp()
       AND u.account_state='ACTIVE' AND (u.state_changed_at IS NULL OR d.created_at>=u.state_changed_at))
      GROUP BY 1,2""",step)
    return {(r["lat_key"],r["lng_key"]):r["demand"] for r in rows}
