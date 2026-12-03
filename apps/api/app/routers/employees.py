from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.core.auth import get_current_employee, get_db, get_employee_permissions, require_permission
from app.core.security import hash_password
from app.models.employee import Employee
from app.models.role import Role
from app.models.role_permission import RolePermission
from app.schemas.employee import (
    EmployeeCreate,
    EmployeeDetailResponse,
    EmployeeUpdate,
    RoleResponse,
)

router = APIRouter(tags=["employees & teams"])


def _format_employee(emp: Employee) -> EmployeeDetailResponse:
    perms = sorted(list(get_employee_permissions(emp)))
    return EmployeeDetailResponse(
        id=emp.id,
        organization_id=emp.organization_id,
        organization_name=emp.organization.name if emp.organization else "",
        role_id=emp.role_id,
        role_name=emp.role.name if emp.role else "",
        name=emp.name,
        email=emp.email,
        department=emp.department,
        status=emp.status,
        created_at=emp.created_at,
        permissions=perms,
    )


@router.get("/employees", response_model=list[EmployeeDetailResponse])
def list_organization_employees(
    department: str | None = None,
    current_employee: Employee = Depends(get_current_employee),
    db: Session = Depends(get_db),
):
    query = (
        db.query(Employee)
        .options(
            joinedload(Employee.organization),
            joinedload(Employee.role)
            .joinedload(Role.role_permissions)
            .joinedload(RolePermission.permission),
        )
        .filter(Employee.organization_id == current_employee.organization_id)
    )

    if department:
        query = query.filter(Employee.department == department)

    employees = query.order_by(Employee.created_at.asc()).all()
    return [_format_employee(emp) for emp in employees]


@router.post(
    "/employees",
    response_model=EmployeeDetailResponse,
    status_code=status.HTTP_201_CREATED,
)
def invite_or_create_employee(
    payload: EmployeeCreate,
    current_employee: Employee = Depends(get_current_employee),
    db: Session = Depends(get_db),
):
    # Check permissions
    caller_perms = get_employee_permissions(current_employee)
    if "employee.manage" not in caller_perms and current_employee.role.name not in ["Admin", "Manager"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Permission denied: manager or employee.manage permission required",
        )

    # Verify role exists and belongs to current organization
    role = (
        db.query(Role)
        .filter(
            Role.id == payload.role_id,
            Role.organization_id == current_employee.organization_id,
        )
        .first()
    )
    if not role:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Role not found in your organization",
        )

    # Check for existing email
    existing_emp = (
        db.query(Employee)
        .filter(Employee.email == payload.email.strip().lower())
        .first()
    )
    if existing_emp:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An employee with this email already exists",
        )

    new_emp = Employee(
        organization_id=current_employee.organization_id,
        role_id=payload.role_id,
        name=payload.name.strip(),
        email=payload.email.strip().lower(),
        hashed_password=hash_password(payload.password),
        department=payload.department,
        status="Active",
    )

    db.add(new_emp)
    db.commit()
    db.refresh(new_emp)
    return _format_employee(new_emp)


@router.patch("/employees/{employee_id}", response_model=EmployeeDetailResponse)
def update_employee(
    employee_id: int,
    payload: EmployeeUpdate,
    current_employee: Employee = Depends(get_current_employee),
    db: Session = Depends(get_db),
):
    # Check permissions
    caller_perms = get_employee_permissions(current_employee)
    if "employee.manage" not in caller_perms and current_employee.role.name not in ["Admin", "Manager"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Permission denied: manager or employee.manage permission required",
        )

    emp = (
        db.query(Employee)
        .filter(
            Employee.id == employee_id,
            Employee.organization_id == current_employee.organization_id,
        )
        .first()
    )
    if not emp:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Employee not found in your organization",
        )

    # Prevent deactivating yourself
    if payload.status and payload.status != "Active" and emp.id == current_employee.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot deactivate your own account",
        )

    if payload.role_id:
        role = (
            db.query(Role)
            .filter(
                Role.id == payload.role_id,
                Role.organization_id == current_employee.organization_id,
            )
            .first()
        )
        if not role:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Role not found in your organization",
            )
        emp.role_id = payload.role_id

    if payload.name:
        emp.name = payload.name.strip()
    if payload.department is not None:
        emp.department = payload.department
    if payload.status:
        emp.status = payload.status

    db.commit()
    db.refresh(emp)
    return _format_employee(emp)


@router.get("/roles", response_model=list[RoleResponse])
def list_organization_roles(
    current_employee: Employee = Depends(get_current_employee),
    db: Session = Depends(get_db),
):
    roles = (
        db.query(Role)
        .options(
            joinedload(Role.role_permissions).joinedload(RolePermission.permission)
        )
        .filter(Role.organization_id == current_employee.organization_id)
        .all()
    )

    out = []
    for r in roles:
        perms = [
            rp.permission.name for rp in r.role_permissions if rp.permission and rp.permission.name
        ]
        out.append(
            RoleResponse(
                id=r.id,
                name=r.name,
                description=r.description,
                permissions=sorted(perms),
            )
        )
    return out

