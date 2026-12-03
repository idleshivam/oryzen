from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


DiscrepancyField = Literal[
    "total_weight",
    "hts_codes",
    "package_count",
    "consignee_details",
    "item_description",
    "item_hts_code",
]


class DocumentValue(BaseModel):
    doc_type: Literal["Bill of Lading", "Commercial Invoice", "Packing List"]
    value: str


class DocumentDiscrepancyFinding(BaseModel):
    field: DiscrepancyField
    severity: Literal["warning", "high"]
    line_reference: str = Field(max_length=100)
    explanation: str = Field(max_length=1000)
    confidence: float = Field(ge=0, le=1)
    document_values: list[DocumentValue] = Field(min_length=2, max_length=3)


class DocumentDiscrepancyResponse(BaseModel):
    shipment_id: int
    status: Literal[
        "pending",
        "clear",
        "flagged",
        "unavailable",
        "failed",
    ]
    summary: str
    missing_document_types: list[str]
    document_ids: list[int]
    findings: list[DocumentDiscrepancyFinding]
    model_name: str | None
    error_message: str | None
    created_at: datetime | None


class DiscrepancyFactsExtractionRequest(BaseModel):
    extracted_text: str = Field(min_length=1, max_length=80000)
