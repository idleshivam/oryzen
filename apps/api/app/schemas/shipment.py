from datetime import datetime
from typing import Literal

from pydantic import BaseModel


ShipmentStatus = Literal[
    "Draft",
    "Booking Confirmed",
    "Cargo Received",
    "Export Customs",
    "Customs Filing Pending",
    "Cleared",
    "Gate-in Pending",
    "In Transit",
    "At Port",
    "Import Customs",
    "Out for Delivery",
    "Delivered",
]


class ShipmentCreate(BaseModel):
    job_id: int
    reference_no: str
    status: ShipmentStatus = "Draft"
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


class ShipmentStatusTransition(BaseModel):
    status: str
    note: str | None = None
    location: str | None = None