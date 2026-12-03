from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class TrackingLinkCreate(BaseModel):
    expires_in_days: int = Field(default=30, ge=1, le=365)


class TrackingLinkResponse(BaseModel):
    token: str
    tracking_path: str
    expires_at: datetime


class PublicMilestone(BaseModel):
    stage: str
    title: str
    location: str | None
    occurred_at: datetime


class PublicContainer(BaseModel):
    container_number: str
    status: str
    discharge_date: datetime | None
    gated_out_date: datetime | None
    empty_return_date: datetime | None

    model_config = ConfigDict(from_attributes=True)


class PublicCustomsDocument(BaseModel):
    name: str
    doc_type: str
    file_url: str


class PublicTrackingResponse(BaseModel):
    reference_no: str
    status: str
    mode: str
    origin: str
    destination: str
    etd: datetime | None
    eta: datetime | None
    carrier: str | None
    vessel: str | None
    voyage_no: str | None
    current_location: str | None
    milestones: list[PublicMilestone]
    containers: list[PublicContainer]
    customs_documents: list[PublicCustomsDocument]
