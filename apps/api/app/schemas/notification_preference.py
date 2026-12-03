from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


NotificationChannel = Literal["email", "sms", "whatsapp"]


class NotificationPreferenceUpdate(BaseModel):
    enabled: bool


class NotificationConsentCreate(BaseModel):
    consent_source: str = Field(min_length=1, max_length=100)


class NotificationPreferenceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int | None
    customer_id: int
    channel: NotificationChannel
    enabled: bool
    consent_status: Literal["not_provided", "active", "revoked"]
    consented_at: datetime | None
    consent_recipient: str | None
    consent_source: str | None
    revoked_at: datetime | None
    created_at: datetime | None
    updated_at: datetime | None
