from datetime import datetime
from pydantic import BaseModel, ConfigDict, computed_field

from app.services.container_clocks import (
    clock_escalation,
    clock_hours_remaining,
    clock_penalty_exposure,
    highest_escalation,
)


class ShipmentContainerCreate(BaseModel):
    container_number: str
    seal_number: str | None = None
    container_type: str = "40HC"
    tare_weight: float | None = None
    payload_weight: float | None = None
    free_days: int = 7
    discharge_date: datetime | None = None
    last_free_date: datetime | None = None
    demurrage_free_until: datetime | None = None
    daily_demurrage_rate: float = 0.0
    detention_free_days: int | None = None
    detention_free_until: datetime | None = None
    gated_out_date: datetime | None = None
    empty_return_date: datetime | None = None
    return_depot: str | None = None
    status: str = "Onboard Vessel"
    daily_detention_rate: float = 150.0
    rate_currency: str = "USD"


class ShipmentContainerUpdate(BaseModel):
    container_number: str | None = None
    seal_number: str | None = None
    container_type: str | None = None
    tare_weight: float | None = None
    payload_weight: float | None = None
    free_days: int | None = None
    discharge_date: datetime | None = None
    last_free_date: datetime | None = None
    demurrage_free_until: datetime | None = None
    daily_demurrage_rate: float | None = None
    detention_free_days: int | None = None
    detention_free_until: datetime | None = None
    gated_out_date: datetime | None = None
    empty_return_date: datetime | None = None
    return_depot: str | None = None
    status: str | None = None
    daily_detention_rate: float | None = None
    rate_currency: str | None = None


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
    demurrage_free_until: datetime | None
    daily_demurrage_rate: float
    detention_free_days: int | None
    detention_free_until: datetime | None
    gated_out_date: datetime | None
    empty_return_date: datetime | None
    return_depot: str | None
    status: str
    daily_detention_rate: float
    rate_currency: str
    created_at: datetime

    @computed_field
    @property
    def demurrage_hours_remaining(self) -> float | None:
        return clock_hours_remaining(
            self.demurrage_free_until or self.last_free_date, self.gated_out_date
        )

    @computed_field
    @property
    def demurrage_penalty_exposure(self) -> float:
        return clock_penalty_exposure(
            self.demurrage_free_until or self.last_free_date,
            self.daily_demurrage_rate,
            self.gated_out_date,
        )

    @computed_field
    @property
    def demurrage_escalation(self) -> str | None:
        return clock_escalation(
            self.demurrage_free_until or self.last_free_date, self.gated_out_date
        )

    @computed_field
    @property
    def detention_hours_remaining(self) -> float | None:
        return clock_hours_remaining(
            self.detention_free_until, self.empty_return_date
        )

    @computed_field
    @property
    def detention_penalty_exposure(self) -> float:
        return clock_penalty_exposure(
            self.detention_free_until,
            self.daily_detention_rate,
            self.empty_return_date,
        )

    @computed_field
    @property
    def detention_escalation(self) -> str | None:
        return clock_escalation(
            self.detention_free_until, self.empty_return_date
        )

    @computed_field
    @property
    def escalation_level(self) -> str | None:
        return highest_escalation(
            self.demurrage_escalation, self.detention_escalation
        )

    model_config = ConfigDict(from_attributes=True)

