from datetime import datetime
from pydantic import BaseModel, ConfigDict


class TimelineEventCreate(BaseModel):
    stage: str
    title: str
    description: str | None = None
    location: str | None = None
    occurred_at: datetime


class TimelineEventResponse(BaseModel):
    id: int
    shipment_id: int
    stage: str
    title: str
    description: str | None
    location: str | None
    actor: str | None
    occurred_at: datetime
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

