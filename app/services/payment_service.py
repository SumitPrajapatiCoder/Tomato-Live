import json
from pydantic import ValidationError
from app.config.db_config import get_db
from app.core.errors import AppError, not_found
from app.core.security import verify_webhook
from app.repositories import order_repository as orders, payment_repository as payments, idempotency_repository as idem
from app.schemas.payment_schema import PaymentEvent
from app.services.events_service import publish

async def handle(raw, signature):
    verify_webhook(raw,signature)
    try:
        body=json.loads(raw)
        if not isinstance(body,dict) or not isinstance(body.get("type"),str):
            raise ValueError("type required")
        if body["type"]!="payment.succeeded":
            return {"ignored":True}
        event=PaymentEvent.model_validate(body)
    except (ValueError,ValidationError,UnicodeDecodeError) as exc:
        raise AppError(400,"INVALID_EVENT","Invalid payment event") from exc
    async with get_db().acquire() as conn:
        async with conn.transaction():
            await idem.lock_key(conn,"payment:"+event.id)
            old=await payments.find_event(conn,event.id)
            if old:
                if old["order_id"]!=event.data.order_id or old["amount"]!=event.data.amount:
                    raise AppError(409,"EVENT_CONFLICT","Event ID reused with different data")
                return {"status":"duplicate_ignored"}
            row=await orders.find_order(conn,event.data.order_id,lock=True)
            if not row:
                raise not_found()
            if row["status"]=="CANCELLED":
                raise AppError(409,"ORDER_CANCELLED","Cannot pay a cancelled order")
            if row["total"]!=event.data.amount:
                raise AppError(409,"AMOUNT_MISMATCH","Payment amount must match order total")
            if row['payment_status']=='PAID':
                raise AppError(409,'ALREADY_PAID','Order already paid by another event')
            await payments.insert_event(conn,event.id,event.data.order_id,event.data.amount)
            await payments.mark_paid(conn,event.data.order_id)
    await publish(event.data.order_id,{"type":"payment","payment_status":"PAID"})
    return {"status":"ok","event_id":event.id}
