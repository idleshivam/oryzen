from datetime import datetime

from pydantic import BaseModel, ConfigDict


class JobCreate(BaseModel):
    customer_name: str
    origin: str
    destination: str
    transport_mode: str
    cargo_profile: str


class JobResponse(BaseModel):
    id: int
    customer_name: str
    origin: str
    destination: str
    transport_mode: str
    cargo_profile: str
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)