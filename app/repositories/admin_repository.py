from app.core.security import Actor
from app.repositories import dashboard_repository, order_repository

# Fixed, server-controlled identifier map: never interpolate a request-provided column.
ORDER_COLUMN={"customer":"customer_id","restaurant":"restaurant_id","rider":"rider_id"}
USER_FILTER="""role=$1 AND ($2='' OR strpos(lower(coalesce(display_name,'')),lower($2))>0
 OR strpos(lower(coalesce(email,'')),lower($2))>0 OR strpos(id::text,lower($2))>0)"""

async def role_counts(conn):
    return await conn.fetch("SELECT role,COUNT(*) AS count FROM users GROUP BY role")

async def rider_ids(conn):
    return await conn.fetch("SELECT id FROM users WHERE role='rider' AND account_state='ACTIVE'")

async def accounts(conn,role,search,limit,offset):
    col=ORDER_COLUMN[role]
    total=await conn.fetchval("SELECT COUNT(*) FROM users WHERE "+USER_FILTER,role,search)
    rows=await conn.fetch(f"""WITH selected AS (
          SELECT id,role,display_name,email,capacity,created_at,account_state,state_changed_at FROM users
          WHERE {USER_FILTER} ORDER BY created_at DESC,id LIMIT $3 OFFSET $4
        )
        SELECT s.*, a.total_orders,a.active_orders,a.delivered_orders,a.paid_orders
        FROM selected s CROSS JOIN LATERAL (
          SELECT COUNT(*) AS total_orders,
            COUNT(*) FILTER(WHERE status IN ('PLACED','ACCEPTED','READY','PICKED_UP')) AS active_orders,
            COUNT(*) FILTER(WHERE status='DELIVERED') AS delivered_orders,
            COUNT(*) FILTER(WHERE payment_status='PAID') AS paid_orders
          FROM orders o WHERE o.{col}=s.id
        ) a ORDER BY s.created_at DESC,s.id""",role,search,limit,offset)
    return total,rows

async def account(conn,uid):
    return await conn.fetchrow("SELECT id,role,display_name,email,capacity,created_at,account_state,state_changed_at FROM users WHERE id=$1 AND role IN ('customer','restaurant','rider')",uid)

async def account_activity(conn,row):
    actor=Actor(row["id"],row["role"])
    stats=await dashboard_repository.counts(conn,actor)
    recent=await order_repository.actor_orders(conn,actor,10,0)
    return stats,recent


async def active_delay_rows(conn):
    return await conn.fetch("""SELECT status,payment_status,rider_id,updated_at FROM orders WHERE status IN ('PLACED','ACCEPTED','READY','PICKED_UP')""")
