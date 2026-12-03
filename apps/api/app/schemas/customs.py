from datetime import datetime
from pydantic import BaseModel, ConfigDict


class CustomsClearanceCreate(BaseModel):
    filing_type: str = "Import"
    document_number: str | None = None
    filing_date: datetime | None = None
    port_code: str
    customs_house: str | None = None
    status: str = "Checklist Pending"
    assessable_value: float | None = None
    duty_amount: float | None = None
    remarks: str | None = None


class CustomsClearanceUpdate(BaseModel):
    filing_type: str | None = None
    document_number: str | None = None
    filing_date: datetime | None = None
    port_code: str | None = None
    customs_house: str | None = None
    status: str | None = None
    assessable_value: float | None = None
    duty_amount: float | None = None
    duty_paid_at: datetime | None = None
    out_of_charge_at: datetime | None = None
    remarks: str | None = None


class CustomsClearanceResponse(BaseModel):
    id: int
    shipment_id: int
    filing_type: str
    document_number: str | None
    filing_date: datetime | None
    port_code: str | None
    customs_house: str | None
    status: str
    assessable_value: float | None
    duty_amount: float | None
    duty_paid_at: datetime | None
    out_of_charge_at: datetime | None
    remarks: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

