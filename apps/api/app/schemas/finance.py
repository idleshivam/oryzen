from datetime import datetime
from pydantic import BaseModel, ConfigDict


class ShipmentChargeItemCreate(BaseModel):
    category: str
    description: str
    currency: str = "USD"
    buy_amount: float = 0.0
    sell_amount: float = 0.0
    is_disbursement: bool = False
    invoice_id: int | None = None


class ShipmentChargeItemResponse(BaseModel):
    id: int
    shipment_id: int
    invoice_id: int | None
    category: str
    description: str
    currency: str
    buy_amount: float
    sell_amount: float
    is_disbursement: bool
    created_at: datetime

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
    total_invoiced: float
    total_paid: float
    outstanding_balance: float

