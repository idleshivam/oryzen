from typing import Callable
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session, joinedload

from app.database import SessionLocal
from app.core.security import decode_access_token
from app.models.employee import Employee
from app.models.role import Role
from app.models.role_permission import RolePermission
from app.models.permission import Permission

security = HTTPBearer(auto_error=False)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_current_employee(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
    db: Session = Depends(get_db),
) -> Employee:
    """Authenticates the bearer token and returns the current Employee."""
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = credentials.credentials
    payload = decode_access_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token is invalid or expired",
            headers={"WWW-Authenticate": "Bearer"},
        )

    employee_id = payload.get("sub")
    if not employee_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token missing subject identifier",
            headers={"WWW-Authenticate": "Bearer"},
        )

    employee = (
        db.query(Employee)
        .options(
            joinedload(Employee.organization),
            joinedload(Employee.role)
            .joinedload(Role.role_permissions)
            .joinedload(RolePermission.permission),
        )
        .filter(Employee.id == int(employee_id))
        .first()
    )

    if not employee:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Employee not found",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if employee.status != "Active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Employee account is deactivated",
        )

    return employee


def get_employee_permissions(employee: Employee) -> set[str]:
    """Helper to extract a flat set of permission strings for an employee."""
    if not employee.role or not employee.role.role_permissions:
        return set()

    permissions = set()
    for rp in employee.role.role_permissions:
        if rp.permission and rp.permission.name:
            permissions.add(rp.permission.name)
    return permissions


def require_permission(required_perm: str) -> Callable:
    """Route dependency that enforces a specific permission."""
    def dependency(employee: Employee = Depends(get_current_employee)) -> Employee:
        perms = get_employee_permissions(employee)
        if required_perm not in perms:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission denied: '{required_perm}' required",
            )
        return employee

    return dependency

