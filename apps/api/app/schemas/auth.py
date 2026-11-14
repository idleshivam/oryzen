from pydantic import BaseModel, EmailStr, ConfigDict


class LoginRequest(BaseModel):
    email: str
    password: str


class EmployeeSummary(BaseModel):
    id: int
    name: str
    email: str
    organization_id: int
    organization_name: str
    role_id: int
    role_name: str
    department: str | None = None
    permissions: list[str]

    model_config = ConfigDict(from_attributes=True)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    employee: EmployeeSummary


class RegisterRequest(BaseModel):
    organization_name: str
    organization_code: str
    admin_name: str
    admin_email: str
    password: str
    department: str | None = "Management"

