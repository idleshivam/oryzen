from datetime import datetime
from pydantic import BaseModel, ConfigDict


class ShipmentDocumentCreate(BaseModel):
    name: str
    doc_type: str
    file_url: str
    file_size: str | None = None
    status: str = "Pending"
    uploaded_by: str | None = None


class ShipmentDocumentResponse(BaseModel):
    id: int
    shipment_id: int
    name: str
    doc_type: str
    file_url: str
    file_size: str | None
    status: str
    uploaded_by: str | None
    uploaded_at: datetime

    model_config = ConfigDict(from_attributes=True)

