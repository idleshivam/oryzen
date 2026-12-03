from datetime import datetime
from pydantic import AliasChoices, BaseModel, ConfigDict, Field, computed_field, model_validator


class ShipmentChargeItemCreate(BaseModel):
    category: str
    description: str
    currency: str = "USD"
    cost_amount: float | None = Field(
        default=None,
        validation_alias=AliasChoices("cost_amount", "buy_amount"),
    )
    buy_amount: float | None = None
    sell_amount: float | None = None
    is_disbursement: bool = False
    invoice_id: int | None = None
    taxable: bool | None = None
    tax_rate_percent: float = Field(default=0.0, ge=0, le=100)

    @model_validator(mode="after")
    def validate_charge_amounts(self):
        if (
            self.cost_amount is not None
            and self.buy_amount is not None
            and self.cost_amount != self.buy_amount
        ):
            raise ValueError("cost_amount and buy_amount must match when both are supplied")

        if self.cost_amount is None:
            self.cost_amount = self.buy_amount if self.buy_amount is not None else 0.0

        if self.sell_amount is None:
            self.sell_amount = self.cost_amount if self.is_disbursement else 0.0

        if self.is_disbursement:
            if self.sell_amount != self.cost_amount:
                raise ValueError("Pass-through disbursements must be billed at cost")
            if self.tax_rate_percent != 0:
                raise ValueError("Pass-through disbursements cannot have tax markup")
            self.taxable = False
        elif self.taxable is None:
            self.taxable = True

        return self


class ShipmentChargeItemResponse(BaseModel):
    id: int
    shipment_id: int
    invoice_id: int | None
    category: str
    description: str
    currency: str
    cost_amount: float
    buy_amount: float
    sell_amount: float
    is_disbursement: bool
    taxable: bool
    tax_rate_percent: float
    created_at: datetime

    @computed_field
    @property
    def tax_amount(self) -> float:
        if not self.taxable or self.is_disbursement:
            return 0.0
        return round(self.sell_amount * self.tax_rate_percent / 100, 2)

    model_config = ConfigDict(from_attributes=True)


class ShipmentInvoiceCreate(BaseModel):
    invoice_number: str
    currency: str = "USD"
    due_date: datetime | None = None
    notes: str | None = None


class ShipmentInvoiceResponse(BaseModel):
    id: int
    shipment_id: int
    invoice_number: str
    currency: str
    total_amount: float
    status: str
    issued_date: datetime | None
    due_date: datetime | None
    paid_date: datetime | None
    notes: str | None
    created_at: datetime
    charge_items: list[ShipmentChargeItemResponse] = []

    model_config = ConfigDict(from_attributes=True)


class FinancialSummary(BaseModel):
    currency: str = "USD"
    total_revenue: float
    total_cost: float
    gross_profit: float
    margin_percentage: float
    tax_collected: float
    total_invoiced: float
    total_paid: float
    outstanding_balance: float

