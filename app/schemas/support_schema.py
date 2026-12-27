from uuid import UUID
from pydantic import BaseModel, Field

class SupportReq(BaseModel):
    order_id: UUID
    question: str = Field(min_length=1, max_length=1000)

class SupportResponse(BaseModel):
    order_id: UUID
    status: str
    delay_reason: str
    eta_seconds: int
    answer: str
    tool: str
    mode: str
