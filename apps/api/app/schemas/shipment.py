from datetime import datetime

from pydantic import BaseModel


class ShipmentCreate(BaseModel):
    job_id: int
    reference_no: str
    status: str = "Booking Confirmed"
    mode: str
    origin: str
    destination: str
    etd: datetime | None = None
    eta: datetime | None = None
    carrier: str | None = None
    vessel: str | None = None
    voyage_no: str | None = None
    bl: str | None = None
    container_count: int = 0
    container_type: str | None = None
    weight: str | None = None
    volume: str | None = None
    commodity: str | None = None
    incoterm: str | None = None