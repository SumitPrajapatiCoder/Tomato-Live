from decimal import Decimal
from uuid import UUID
from pydantic import BaseModel, Field

class PaymentData(BaseModel):
    order_id: UUID
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)

class PaymentEvent(BaseModel):
    id: str = Field(min_length=1, max_length=200)
    type: str
    data: PaymentData
