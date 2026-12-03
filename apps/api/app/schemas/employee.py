from datetime import datetime
from pydantic import BaseModel, ConfigDict, EmailStr


class RoleResponse(BaseModel):
    id: int
    name: str
    description: str | None = None
    permissions: list[str] = []

    model_config = ConfigDict(from_attributes=True)


class EmployeeCreate(BaseModel):
    name: str
    email: str
    password: str
    role_id: int
    department: str | None = None


class EmployeeUpdate(BaseModel):
    name: str | None = None
    role_id: int | None = None
    department: str | None = None
    status: str | None = None  # "Active" or "Inactive"


class EmployeeDetailResponse(BaseModel):
    id: int
    organization_id: int
    organization_name: str
    role_id: int
    role_name: str
    name: str
    email: str
    department: str | None = None
    status: str
    created_at: datetime
    permissions: list[str] = []

    model_config = ConfigDict(from_attributes=True)

