BEGIN;
CREATE TABLE IF NOT EXISTS restaurant_profiles (
    restaurant_id UUID PRIMARY KEY REFERENCES users(id),
    pickup_address TEXT NOT NULL,
    pickup_lat DOUBLE PRECISION NOT NULL CHECK(pickup_lat BETWEEN -85.05112878 AND 85.05112878),
    pickup_lng DOUBLE PRECISION NOT NULL CHECK(pickup_lng BETWEEN -180 AND 180)
);
CREATE TABLE IF NOT EXISTS menu_items (
    id UUID PRIMARY KEY,
    restaurant_id UUID NOT NULL REFERENCES users(id),
    name TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    category TEXT NOT NULL,
    price NUMERIC(12,2) NOT NULL CHECK(price>0),
    image_url TEXT,
    available BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE UNIQUE INDEX IF NOT EXISTS menu_restaurant_name_idx ON menu_items(restaurant_id,LOWER(name));
CREATE INDEX IF NOT EXISTS menu_available_idx ON menu_items(restaurant_id,available);
CREATE TABLE IF NOT EXISTS order_items (
    order_id UUID NOT NULL REFERENCES orders(id),
    menu_item_id UUID NOT NULL REFERENCES menu_items(id),
    item_name TEXT NOT NULL,
    quantity INTEGER NOT NULL CHECK(quantity BETWEEN 1 AND 99),
    unit_price NUMERIC(12,2) NOT NULL CHECK(unit_price>0),
    PRIMARY KEY(order_id,menu_item_id)
);
ALTER TABLE orders ADD COLUMN IF NOT EXISTS delivery_address TEXT;
COMMIT;
