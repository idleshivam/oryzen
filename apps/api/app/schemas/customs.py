from datetime import datetime
from decimal import Decimal
import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class CustomsClearanceCreate(BaseModel):
    filing_type: Literal["Import", "Export"] = "Import"
    tariff_country: str = "IN"
    document_number: str | None = None
    filing_date: datetime | None = None
    port_code: str
    customs_house: str | None = None
    status: str = "Checklist Pending"
    assessable_value: float | None = None
    duty_amount: float | None = None
    remarks: str | None = None

    @field_validator("tariff_country")
    @classmethod
    def normalize_tariff_country(cls, value: str) -> str:
        normalized = value.strip().upper()
        if not re.fullmatch(r"[A-Z]{2}", normalized):
            raise ValueError("tariff_country must be a two-letter ISO code")
        return normalized


class CustomsClearanceUpdate(BaseModel):
    filing_type: Literal["Import", "Export"] | None = None
    tariff_country: str | None = None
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

    @field_validator("tariff_country")
    @classmethod
    def normalize_optional_tariff_country(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip().upper()
        if not re.fullmatch(r"[A-Z]{2}", normalized):
            raise ValueError("tariff_country must be a two-letter ISO code")
        return normalized


class CustomsClearanceResponse(BaseModel):
    id: int
    shipment_id: int
    filing_type: str
    tariff_country: str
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


class CustomsTariffRateCreate(BaseModel):
    country_code: str = "IN"
    hs_code: str
    description: str
    bcd_rate_percent: Decimal = Field(ge=0, le=100)
    gst_rate_percent: Decimal = Field(ge=0, le=100)
    cess_rate_percent: Decimal = Field(ge=0, le=100)

    @field_validator("country_code")
    @classmethod
    def normalize_country_code(cls, value: str) -> str:
        normalized = value.strip().upper()
        if not re.fullmatch(r"[A-Z]{2}", normalized):
            raise ValueError("country_code must be a two-letter ISO code")
        return normalized

    @field_validator("hs_code")
    @classmethod
    def normalize_hs_code(cls, value: str) -> str:
        normalized = re.sub(r"\s+", "", value)
        if not re.fullmatch(r"\d{6,12}", normalized):
            raise ValueError("hs_code must contain 6 to 12 digits")
        return normalized


class CustomsTariffRateUpdate(BaseModel):
    description: str | None = None
    bcd_rate_percent: Decimal | None = Field(default=None, ge=0, le=100)
    gst_rate_percent: Decimal | None = Field(default=None, ge=0, le=100)
    cess_rate_percent: Decimal | None = Field(default=None, ge=0, le=100)


class CustomsTariffRateResponse(BaseModel):
    id: int
    country_code: str
    hs_code: str
    description: str
    bcd_rate_percent: float
    gst_rate_percent: float
    cess_rate_percent: float

    model_config = ConfigDict(from_attributes=True)


class CustomsDutyLineItemCreate(BaseModel):
    hs_code: str
    assessable_value: Decimal = Field(gt=0, max_digits=14, decimal_places=2)
    description: str | None = None

    @field_validator("hs_code")
    @classmethod
    def normalize_hs_code(cls, value: str) -> str:
        normalized = re.sub(r"\s+", "", value)
        if not re.fullmatch(r"\d{6,12}", normalized):
            raise ValueError("hs_code must contain 6 to 12 digits")
        return normalized


class CustomsDutyLineItemResponse(BaseModel):
    id: int
    customs_clearance_id: int
    tariff_rate_id: int
    hs_code: str
    description: str
    assessable_value: float
    bcd_rate_percent: float
    gst_rate_percent: float
    cess_rate_percent: float
    bcd_amount: float
    gst_amount: float
    cess_amount: float
    total_duty: float

    model_config = ConfigDict(from_attributes=True)


class CustomsDutySummary(BaseModel):
    line_items: list[CustomsDutyLineItemResponse]
    estimated_duty_amount: float
    challan_duty_amount: float | None
    duties_matched: bool


class CustomsDocumentChecklistItem(BaseModel):
    doc_type: str
    status: str
    document_id: int | None


class CustomsDocumentChecklistResponse(BaseModel):
    direction: str
    ready: bool
    required_documents: list[CustomsDocumentChecklistItem]
    missing_documents: list[str]


class ShipmentDocumentReview(BaseModel):
    status: Literal["Received", "Verified", "Rejected"]

