from pydantic import BaseModel, Field
from app.schemas.rider_schema import LocationReq

class EvalActorsReq(BaseModel):
    riders: int = Field(ge=0, le=100)
    restaurants: int = Field(ge=0, le=100)
    customers: int = Field(ge=0, le=100)
    near: LocationReq
    rider_capacity: int = Field(default=2, ge=1, le=20)
