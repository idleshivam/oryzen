import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.main import app
from app.core.auth import get_db
from app.core.security import hash_password, create_access_token
from app.models.organization import Organization
from app.models.role import Role
from app.models.permission import Permission
from app.models.role_permission import RolePermission
from app.models.employee import Employee
from app.models.customer import Customer
from app.models.job import Job
from app.models.shipment import Shipment
from app.models.customs import CustomsClearance
from app.models.container import ShipmentContainer
from app.models.finance import ShipmentInvoice, ShipmentChargeItem

# Use in-memory SQLite for high-speed, isolated unit and integration testing
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="session", autouse=True)
def setup_database():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db_session():
    connection = engine.connect()
    transaction = connection.begin()
    session = TestingSessionLocal(bind=connection)

    yield session

    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def seed_data(db_session):
    """Seeds two isolated tenant organizations (Org A and Org B) with roles and admin users."""
    # Organization A
    org_a = Organization(name="Oryzen Global Logistics", code="ORZ-GL")
    db_session.add(org_a)
    db_session.flush()

    # Organization B
    org_b = Organization(name="Competitor Freight Ltd", code="COMP-FL")
    db_session.add(org_b)
    db_session.flush()

    # Permissions
    perms = [
        "shipment.view", "shipment.create", "shipment.update", "shipment.assign",
        "customer.view", "customer.create", "customer.update",
        "job.view", "job.create",
        "employee.view", "employee.manage", "customs.view", "customs.update", "finance.view"
    ]
    perm_objs = {}
    for p_name in perms:
        p = Permission(name=p_name, description=p_name)
        db_session.add(p)
        perm_objs[p_name] = p
    db_session.flush()

    # Admin Role for Org A
    role_admin_a = Role(organization_id=org_a.id, name="Admin", description="Admin for Org A")
    db_session.add(role_admin_a)
    db_session.flush()

    # Ops Role for Org A
    role_ops_a = Role(organization_id=org_a.id, name="Operations", description="Ops for Org A")
    db_session.add(role_ops_a)
    db_session.flush()

    # Admin Role for Org B
    role_admin_b = Role(organization_id=org_b.id, name="Admin", description="Admin for Org B")
    db_session.add(role_admin_b)
    db_session.flush()

    # Link permissions to role_admin_a
    for p in perm_objs.values():
        db_session.add(RolePermission(role_id=role_admin_a.id, permission_id=p.id))
        db_session.add(RolePermission(role_id=role_admin_b.id, permission_id=p.id))
    db_session.flush()

    # Admin Employee for Org A
    admin_a = Employee(
        organization_id=org_a.id,
        role_id=role_admin_a.id,
        name="Alice Admin",
        email="alice@oryzen.com",
        hashed_password=hash_password("admin_pass_123"),
        status="Active",
        department="Executive",
    )
    # Ops Employee for Org A
    ops_a = Employee(
        organization_id=org_a.id,
        role_id=role_ops_a.id,
        name="Bob Ops",
        email="bob@oryzen.com",
        hashed_password=hash_password("ops_pass_123"),
        status="Active",
        department="Operations",
    )
    # Admin Employee for Org B
    admin_b = Employee(
        organization_id=org_b.id,
        role_id=role_admin_b.id,
        name="Charlie Competitor",
        email="charlie@competitor.com",
        hashed_password=hash_password("comp_pass_123"),
        status="Active",
        department="Management",
    )
    db_session.add_all([admin_a, ops_a, admin_b])
    db_session.flush()

    # Customer for Org A
    cust_a = Customer(
        organization_id=org_a.id,
        name="Acme Importers",
        code="ACME-01",
        contact="Dave Acme",
        email="dave@acme.com",
    )
    # Customer for Org B
    cust_b = Customer(
        organization_id=org_b.id,
        name="Beta Distributors",
        code="BETA-01",
        contact="Betty Beta",
        email="betty@beta.com",
    )
    db_session.add_all([cust_a, cust_b])
    db_session.commit()

    token_a = create_access_token(data={"sub": str(admin_a.id), "org": org_a.id})
    token_b = create_access_token(data={"sub": str(admin_b.id), "org": org_b.id})

    return {
        "org_a": org_a,
        "org_b": org_b,
        "admin_a": admin_a,
        "ops_a": ops_a,
        "ops_a": ops_a,
        "admin_b": admin_b,
        "role_ops_a": role_ops_a,
        "token_a": token_a,
        "token_b": token_b,
        "cust_a": cust_a,
        "cust_b": cust_b,
    }

