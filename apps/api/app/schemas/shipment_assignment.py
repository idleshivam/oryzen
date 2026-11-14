from datetime import datetime

from pydantic import BaseModel


class ShipmentAssignmentCreate(BaseModel):
    employee_id: int
    assigned_by: int


class ShipmentAssignmentResponse(BaseModel):
    id: int
    shipment_id: int
    employee_id: int
    employee_name: str
    assigned_by: int
    assigned_by_name: str
    status: str
    assigned_at: datetime
