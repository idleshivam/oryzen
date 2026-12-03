from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.container import ShipmentContainerResponse


SplitReason = Literal[
    "customs_inspection",
    "rollover",
    "partial_gate_in",
    "other",
]


class ContainerSplitRequest(BaseModel):
    child_reference_no: str = Field(min_length=1, max_length=100)
    house_bl: str = Field(min_length=1, max_length=100)
    reason: SplitReason
    notes: str | None = Field(default=None, max_length=2000)
    weight: str | None = Field(default=None, max_length=100)
    volume: str | None = Field(default=None, max_length=100)

    model_config = ConfigDict(str_strip_whitespace=True)


class ShipmentSplitWorkItemResponse(BaseModel):
    id: int
    parent_shipment_id: int
    child_shipment_id: int
    container_id: int
    reason: SplitReason
    status: Literal["Completed"]
    notes: str | None
    requested_by_employee_id: int | None
    created_at: datetime
    completed_at: datetime | None

    model_config = ConfigDict(from_attributes=True)


class SplitShipmentSummary(BaseModel):
    id: int
    job_id: int
    parent_shipment_id: int | None
    reference_no: str
    status: str
    mode: str
    origin: str
    destination: str
    carrier: str | None
    vessel: str | None
    voyage_no: str | None
    bl: str | None
    container_count: int
    container_type: str | None
    weight: str | None
    volume: str | None
    commodity: str | None
    incoterm: str | None

    model_config = ConfigDict(from_attributes=True)


class ContainerSplitResponse(BaseModel):
    work_item: ShipmentSplitWorkItemResponse
    parent_shipment: SplitShipmentSummary
    child_shipment: SplitShipmentSummary
    container: ShipmentContainerResponse
