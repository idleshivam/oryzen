from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.auth import get_current_employee, get_db, get_employee_permissions
from app.core.security import create_access_token, hash_password, verify_password
from app.models.employee import Employee
from app.models.organization import Organization
from app.models.role import Role
from app.schemas.auth import EmployeeSummary, LoginRequest, RegisterRequest, TokenResponse

router = APIRouter(prefix="/auth", tags=["auth"])


def _build_employee_summary(employee: Employee) -> EmployeeSummary:
    perms = sorted(list(get_employee_permissions(employee)))
    return EmployeeSummary(
        id=employee.id,
        name=employee.name,
        email=employee.email,
        organization_id=employee.organization_id,
        organization_name=employee.organization.name if employee.organization else "",
        role_id=employee.role_id,
        role_name=employee.role.name if employee.role else "",
        department=employee.department,
        permissions=perms,
    )


@router.post("/login", response_model=TokenResponse)
def login(req: LoginRequest, db: Session = Depends(get_db)):
    employee = db.query(Employee).filter(Employee.email == req.email.strip()).first()

    if not employee:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if employee.status != "Active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Employee account is deactivated",
        )

    # For dev / seeded employees without a password set yet, set password on first login
    if not employee.hashed_password:
        employee.hashed_password = hash_password(req.password)
        db.commit()
        db.refresh(employee)
    else:
        if not verify_password(req.password, employee.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password",
            )

    token = create_access_token(data={"sub": str(employee.id), "org": employee.organization_id})

    return TokenResponse(
        access_token=token,
        token_type="bearer",
        employee=_build_employee_summary(employee),
    )


@router.get("/me", response_model=EmployeeSummary)
def get_me(current_employee: Employee = Depends(get_current_employee)):
    return _build_employee_summary(current_employee)


@router.post("/register", response_model=TokenResponse)
def register_organization(req: RegisterRequest, db: Session = Depends(get_db)):
    # Check if organization code exists
    existing_org = db.query(Organization).filter(Organization.code == req.organization_code.strip()).first()
    if existing_org:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Organization code already exists",
        )

    # Check if employee email exists
    existing_emp = db.query(Employee).filter(Employee.email == req.admin_email.strip()).first()
    if existing_emp:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )

    # 1. Create Organization
    org = Organization(
        name=req.organization_name.strip(),
        code=req.organization_code.strip().upper(),
    )
    db.add(org)
    db.flush()

    # 2. Find or Create Admin Role for this Organization
    admin_role = (
        db.query(Role)
        .filter(Role.organization_id == org.id, Role.name == "Admin")
        .first()
    )
    if not admin_role:
        admin_role = Role(
            organization_id=org.id,
            name="Admin",
            description="System administrator with full permissions",
        )
        db.add(admin_role)
        db.flush()

    # 3. Create Admin Employee
    admin_emp = Employee(
        organization_id=org.id,
        role_id=admin_role.id,
        name=req.admin_name.strip(),
        email=req.admin_email.strip().lower(),
        hashed_password=hash_password(req.password),
        department=req.department or "Management",
        status="Active",
    )
    db.add(admin_emp)
    db.commit()
    db.refresh(admin_emp)

    token = create_access_token(data={"sub": str(admin_emp.id), "org": org.id})

    return TokenResponse(
        access_token=token,
        token_type="bearer",
        employee=_build_employee_summary(admin_emp),
    )

