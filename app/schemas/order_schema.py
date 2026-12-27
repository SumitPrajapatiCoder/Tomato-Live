from decimal import Decimal
from enum import Enum
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field

class OrderStatus(str, Enum):
    PLACED = "PLACED"
    ACCEPTED = "ACCEPTED"
    READY = "READY"
    PICKED_UP = "PICKED_UP"
    DELIVERED = "DELIVERED"
    CANCELLED = "CANCELLED"

class CreateOrderReq(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    restaurant_id: UUID
    total: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    pickup_lat: float = Field(ge=-85.05112878, le=85.05112878)
    pickup_lng: float = Field(ge=-180, le=180)
    drop_lat: float = Field(ge=-90, le=90)
    drop_lng: float = Field(ge=-180, le=180)

class StatusReq(BaseModel):
    status: OrderStatus
    reason: str | None = Field(default=None, max_length=500)

class OrderCreated(BaseModel):
    id: UUID
    status: OrderStatus
    total: float

class OrderDetail(OrderCreated):
    rider_id: UUID | None
    payment_status: str

class OrderStatusResponse(BaseModel):
    id: UUID
    status: OrderStatus
