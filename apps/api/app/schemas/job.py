from datetime import datetime

from pydantic import BaseModel, ConfigDict


class CustomerSummary(BaseModel):
    id: int
    name: str
    code: str

    model_config = ConfigDict(from_attributes=True)


class JobCreate(BaseModel):
    organization_id: int
    customer_id: int
    origin: str
    destination: str
    transport_mode: str
    cargo_profile: str
    status: str = "New"


class JobResponse(BaseModel):
    id: int
    organization_id: int
    customer_id: int
    origin: str
    destination: str
    transport_mode: str
    cargo_profile: str
    status: str
    created_at: datetime
    customer: CustomerSummary | None = None

    model_config = ConfigDict(from_attributes=True)
