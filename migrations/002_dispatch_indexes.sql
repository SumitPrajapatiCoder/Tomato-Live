CREATE INDEX IF NOT EXISTS idx_orders_unassigned_ready
  ON orders(created_at) WHERE status='READY' AND rider_id IS NULL;
CREATE INDEX IF NOT EXISTS idx_offers_order_pending
  ON dispatch_offers(order_id, expires_at) WHERE status='PENDING';
