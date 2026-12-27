BEGIN;
ALTER TABLE users ADD COLUMN IF NOT EXISTS account_state TEXT NOT NULL DEFAULT 'ACTIVE' CHECK(account_state IN ('ACTIVE','BLOCKED','DELETED'));
ALTER TABLE users ADD COLUMN IF NOT EXISTS token_version INTEGER NOT NULL DEFAULT 0;
ALTER TABLE users ADD COLUMN IF NOT EXISTS state_changed_at TIMESTAMPTZ;
CREATE INDEX IF NOT EXISTS idx_users_role_state ON users(role,account_state);
CREATE TABLE IF NOT EXISTS account_audit (
 id UUID PRIMARY KEY, target_id UUID NOT NULL REFERENCES users(id), admin_id UUID NOT NULL REFERENCES users(id),
 previous_state TEXT NOT NULL, new_state TEXT NOT NULL, reason TEXT NOT NULL, created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_account_audit_target ON account_audit(target_id,created_at DESC);
ALTER TABLE menu_items ADD COLUMN IF NOT EXISTS deleted_at TIMESTAMPTZ;
DROP INDEX IF EXISTS menu_restaurant_name_idx;
CREATE UNIQUE INDEX IF NOT EXISTS menu_live_name_idx ON menu_items(restaurant_id,LOWER(name)) WHERE deleted_at IS NULL;
CREATE TABLE IF NOT EXISTS menu_categories (
 id UUID PRIMARY KEY, restaurant_id UUID NOT NULL REFERENCES users(id), name TEXT NOT NULL,
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_menu_categories_name ON menu_categories(restaurant_id,LOWER(name));
INSERT INTO menu_categories(id,restaurant_id,name)
 SELECT gen_random_uuid(),restaurant_id,min(category) FROM menu_items WHERE deleted_at IS NULL GROUP BY restaurant_id,LOWER(category)
 ON CONFLICT DO NOTHING;
CREATE TABLE IF NOT EXISTS order_reviews (
 order_id UUID PRIMARY KEY REFERENCES orders(id), customer_id UUID NOT NULL REFERENCES users(id),
 restaurant_id UUID NOT NULL REFERENCES users(id), rider_id UUID REFERENCES users(id),
 restaurant_rating INTEGER NOT NULL CHECK(restaurant_rating BETWEEN 1 AND 5),
 rider_rating INTEGER CHECK(rider_rating BETWEEN 1 AND 5),
 comment TEXT NOT NULL DEFAULT '', created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_reviews_restaurant ON order_reviews(restaurant_id,created_at DESC);
CREATE INDEX IF NOT EXISTS idx_reviews_rider ON order_reviews(rider_id,created_at DESC);
CREATE INDEX IF NOT EXISTS idx_reviews_customer ON order_reviews(customer_id,created_at DESC);
UPDATE dispatch_offers SET status='EXPIRED' WHERE status='PENDING' AND expires_at<=clock_timestamp();
CREATE UNIQUE INDEX IF NOT EXISTS idx_one_pending_offer ON dispatch_offers(order_id) WHERE status='PENDING';
CREATE INDEX IF NOT EXISTS idx_active_orders_customer ON orders(customer_id) WHERE status IN ('PLACED','ACCEPTED','READY','PICKED_UP');
CREATE INDEX IF NOT EXISTS idx_active_orders_restaurant ON orders(restaurant_id) WHERE status IN ('PLACED','ACCEPTED','READY','PICKED_UP');
COMMIT;
