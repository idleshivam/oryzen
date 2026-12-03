from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)


TransportMode = Literal["Ocean FCL", "Ocean LCL", "Air"]
Money = Annotated[Decimal, Field(max_digits=12, decimal_places=2, ge=0)]
Margin = Annotated[Decimal, Field(max_digits=6, decimal_places=2, ge=0, le=500)]


class FreightRateCardCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    origin: str = Field(min_length=2, max_length=255)
    destination: str = Field(min_length=2, max_length=255)
    transport_mode: TransportMode
    carrier: str = Field(min_length=2, max_length=255)
    currency: str = Field(default="USD", pattern=r"^[A-Z]{3}$")
    freight_cost: Money = Decimal("0.00")
    origin_thc_cost: Money = Decimal("0.00")
    destination_thc_cost: Money = Decimal("0.00")
    cha_fee_cost: Money = Decimal("0.00")
    transport_cost: Money = Decimal("0.00")
    margin_percent: Margin = Decimal("15.00")
    transit_days: int | None = Field(default=None, ge=0, le=120)
    valid_from: date = Field(
        default_factory=lambda: datetime.now(timezone.utc).date()
    )
    valid_until: date | None = None
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("currency", mode="before")
    @classmethod
    def normalize_currency(cls, value: str) -> str:
        return value.upper() if isinstance(value, str) else value

    @model_validator(mode="after")
    def validate_rate_window_and_total(self):
        if self.valid_until and self.valid_until < self.valid_from:
            raise ValueError("valid_until must be on or after valid_from")
        costs = (
            self.freight_cost
            + self.origin_thc_cost
            + self.destination_thc_cost
            + self.cha_fee_cost
            + self.transport_cost
        )
        if costs <= 0:
            raise ValueError("At least one rate component must be greater than zero")
        return self


class FreightRateCardUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    origin: str | None = Field(default=None, min_length=2, max_length=255)
    destination: str | None = Field(default=None, min_length=2, max_length=255)
    transport_mode: TransportMode | None = None
    carrier: str | None = Field(default=None, min_length=2, max_length=255)
    currency: str | None = Field(default=None, pattern=r"^[A-Z]{3}$")
    freight_cost: Money | None = None
    origin_thc_cost: Money | None = None
    destination_thc_cost: Money | None = None
    cha_fee_cost: Money | None = None
    transport_cost: Money | None = None
    margin_percent: Margin | None = None
    transit_days: int | None = Field(default=None, ge=0, le=120)
    valid_from: date | None = None
    valid_until: date | None = None
    is_active: bool | None = None
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("currency", mode="before")
    @classmethod
    def normalize_currency(cls, value: str | None) -> str | None:
        return value.upper() if isinstance(value, str) else value


class FreightRateCardResponse(BaseModel):
    id: int
    organization_id: int
    origin: str
    destination: str
    transport_mode: str
    carrier: str
    currency: str
    freight_cost: Decimal
    origin_thc_cost: Decimal
    destination_thc_cost: Decimal
    cha_fee_cost: Decimal
    transport_cost: Decimal
    margin_percent: Decimal
    transit_days: int | None
    valid_from: date
    valid_until: date | None
    is_active: bool
    notes: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class FreightQuoteCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    customer_id: int = Field(gt=0)
    origin: str = Field(min_length=2, max_length=255)
    destination: str = Field(min_length=2, max_length=255)
    transport_mode: TransportMode
    currency: str = Field(default="USD", pattern=r"^[A-Z]{3}$")
    margin_percent: Margin | None = None
    valid_for_days: int = Field(default=14, ge=1, le=90)
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("currency", mode="before")
    @classmethod
    def normalize_currency(cls, value: str) -> str:
        return value.upper() if isinstance(value, str) else value


class FreightQuoteLineItem(BaseModel):
    code: str
    description: str
    cost_amount: Decimal
    sell_amount: Decimal


class FreightQuoteResponse(BaseModel):
    id: int
    organization_id: int
    customer_id: int
    rate_card_id: int | None
    quote_number: str
    customer_name: str
    customer_address: str | None
    customer_email: str | None
    origin: str
    destination: str
    transport_mode: str
    carrier: str
    currency: str
    transit_days: int | None
    margin_percent: Decimal
    total_cost: Decimal
    total_sell: Decimal
    line_items: list[FreightQuoteLineItem]
    status: str
    valid_until: date
    notes: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
