from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


class ShipmentDocumentCreate(BaseModel):
    name: str
    doc_type: str
    file_url: str
    file_size: str | None = None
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


class DocumentExtractionRequest(BaseModel):
    name: str
    doc_type: Literal[
        "Shipping Bill",
        "Bill of Lading",
        "Commercial Invoice",
        "Customs Challan",
    ]
    file_url: str
    extracted_text: str
    file_size: str | None = None
    uploaded_by: str | None = None


class DocumentExtractionResponse(BaseModel):
    document: ShipmentDocumentResponse
    extracted_fields: dict[str, str | int | float | datetime]
    updated_shipment_fields: list[str]
    updated_customs_fields: list[str]

