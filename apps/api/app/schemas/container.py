from datetime import datetime
from pydantic import BaseModel, ConfigDict


class ShipmentContainerCreate(BaseModel):
    container_number: str
    seal_number: str | None = None
    container_type: str = "40HC"
    tare_weight: float | None = None
    payload_weight: float | None = None
    free_days: int = 7
    discharge_date: datetime | None = None
    last_free_date: datetime | None = None
    gated_out_date: datetime | None = None
    empty_return_date: datetime | None = None
    return_depot: str | None = None
    status: str = "Onboard Vessel"
    daily_detention_rate: float = 150.0


class ShipmentContainerUpdate(BaseModel):
    container_number: str | None = None
    seal_number: str | None = None
    container_type: str | None = None
    tare_weight: float | None = None
    payload_weight: float | None = None
    free_days: int | None = None
    discharge_date: datetime | None = None
    last_free_date: datetime | None = None
    gated_out_date: datetime | None = None
    empty_return_date: datetime | None = None
    return_depot: str | None = None
    status: str | None = None
    daily_detention_rate: float | None = None


class ShipmentContainerResponse(BaseModel):
    id: int
    shipment_id: int
    container_number: str
    seal_number: str | None
    container_type: str
    tare_weight: float | None
    payload_weight: float | None
    free_days: int
    discharge_date: datetime | None
    last_free_date: datetime | None
    gated_out_date: datetime | None
    empty_return_date: datetime | None
    return_depot: str | None
    status: str
    daily_detention_rate: float
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

