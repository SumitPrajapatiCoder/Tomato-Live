from pydantic import BaseModel, ConfigDict, Field
from uuid import UUID
from datetime import datetime

class LocationReq(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    lat: float = Field(ge=-85.05112878, le=85.05112878)
    lng: float = Field(ge=-180, le=180)

class Offer(BaseModel):
    offer_id: UUID
    order_id: UUID
    expires_at: datetime

class OffersResponse(BaseModel):
    offers: list[Offer]
