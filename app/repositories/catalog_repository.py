async def shop(conn,uid,lock=False):
    return await conn.fetchrow("SELECT * FROM restaurant_profiles WHERE restaurant_id=$1"+(" FOR SHARE" if lock else ""),uid)
async def save_shop(conn,uid,req):
    return await conn.fetchrow("""INSERT INTO restaurant_profiles(restaurant_id,pickup_address,pickup_lat,pickup_lng)
      VALUES($1,$2,$3,$4) ON CONFLICT(restaurant_id) DO UPDATE SET pickup_address=excluded.pickup_address,pickup_lat=excluded.pickup_lat,pickup_lng=excluded.pickup_lng RETURNING *""",uid,req.pickup_address,req.pickup_lat,req.pickup_lng)
async def own_menu(conn,uid):
    return await conn.fetch("SELECT * FROM menu_items WHERE restaurant_id=$1 AND deleted_at IS NULL ORDER BY created_at,id",uid)
async def insert_item(conn,uid,item_id,req):
    return await conn.fetchrow("""INSERT INTO menu_items(id,restaurant_id,name,description,category,price,image_url,available)
      VALUES($1,$2,$3,$4,$5,$6,$7,$8) ON CONFLICT DO NOTHING RETURNING *""",item_id,uid,req.name,req.description,req.category,req.price,req.image_url,req.available)
async def update_item(conn,uid,item_id,req):
    return await conn.fetchrow("""UPDATE menu_items SET name=$3,description=$4,category=$5,price=$6,image_url=$7,available=$8
      WHERE id=$1 AND restaurant_id=$2 AND deleted_at IS NULL RETURNING *""",item_id,uid,req.name,req.description,req.category,req.price,req.image_url,req.available)
async def catalog(conn,search,category,limit,offset):
    return await conn.fetch("""SELECT m.*,COALESCE(u.display_name,'Restaurant '||left(u.id::text,8)) AS restaurant_name,p.pickup_address
      FROM menu_items m JOIN restaurant_profiles p ON m.restaurant_id=p.restaurant_id JOIN users u ON m.restaurant_id=u.id
      WHERE m.available AND m.deleted_at IS NULL AND u.role='restaurant' AND u.account_state='ACTIVE' AND ($1='' OR strpos(lower(m.name),lower($1))>0 OR strpos(lower(coalesce(u.display_name,'')),lower($1))>0 OR strpos(lower(m.description),lower($1))>0)
      AND ($2='' OR lower(m.category)=lower($2)) ORDER BY m.created_at DESC,m.id LIMIT $3 OFFSET $4""",search,category,limit,offset)
async def lock_items(conn,uid,ids):
    return await conn.fetch("SELECT * FROM menu_items WHERE restaurant_id=$1 AND id=ANY($2::uuid[]) AND deleted_at IS NULL ORDER BY id FOR SHARE",uid,ids)
async def save_lines(conn,oid,lines,address):
    await conn.executemany("INSERT INTO order_items(order_id,menu_item_id,item_name,quantity,unit_price) VALUES($1,$2,$3,$4,$5)",
        [(oid,row["id"],row["name"],qty,row["price"]) for row,qty in lines])
    await conn.execute("UPDATE orders SET delivery_address=$2 WHERE id=$1",oid,address)
async def order_lines(conn,oid):
    return await conn.fetch("SELECT menu_item_id,item_name,quantity,unit_price FROM order_items WHERE order_id=$1 ORDER BY item_name",oid)
