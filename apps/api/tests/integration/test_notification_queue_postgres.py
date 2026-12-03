import os
import uuid
from datetime import datetime, timedelta

import pytest
from sqlalchemy import create_engine, make_url, text
from sqlalchemy.orm import Session

from app.database import Base
from app.models.customer import Customer
from app.models.job import Job
from app.models.message_queue import MessageQueue
from app.models.organization import Organization
from app.models.shipment import Shipment
from app.models.timeline import TimelineEvent
from app.services.notification_manager import _claim_due_messages


@pytest.fixture(scope="module")
def postgres_schema_engine():
    database_url = os.getenv("POSTGRES_TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("Set POSTGRES_TEST_DATABASE_URL to run PostgreSQL lock tests.")

    url = make_url(database_url)
    if url.get_backend_name() != "postgresql":
        pytest.fail("POSTGRES_TEST_DATABASE_URL must use PostgreSQL.")
    if "test" not in (url.database or "").casefold():
        pytest.fail(
            "POSTGRES_TEST_DATABASE_URL must target a dedicated database "
            "whose name includes 'test'."
        )

    schema_name = f"oryzen_notification_test_{uuid.uuid4().hex}"
    admin_engine = create_engine(url)
    engine = None
    try:
        with admin_engine.begin() as connection:
            connection.execute(text(f'CREATE SCHEMA "{schema_name}"'))
        engine = create_engine(
            url,
            connect_args={"options": f"-csearch_path={schema_name}"},
        )
        Base.metadata.create_all(engine)
        yield engine
    finally:
        if engine is not None:
            engine.dispose()
        with admin_engine.begin() as connection:
            connection.execute(text(f'DROP SCHEMA IF EXISTS "{schema_name}" CASCADE'))
        admin_engine.dispose()


def test_workers_skip_rows_locked_by_another_worker(postgres_schema_engine):
    now = datetime.utcnow()
    with Session(postgres_schema_engine) as db:
        organization = Organization(
            name="Notification Lock Test",
            code=f"NOTIFY-TEST-{uuid.uuid4().hex[:8]}",
        )
        db.add(organization)
        db.flush()
        customer = Customer(
            organization_id=organization.id,
            name="Lock Test Customer",
            code=f"CUST-{uuid.uuid4().hex[:8]}",
            email="lock-test@example.invalid",
        )
        db.add(customer)
        db.flush()
        job = Job(
            organization_id=organization.id,
            customer_id=customer.id,
            origin="Mundra",
            destination="Rotterdam",
            transport_mode="Ocean FCL",
            cargo_profile="Standard",
        )
        db.add(job)
        db.flush()
        shipment = Shipment(
            job_id=job.id,
            reference_no=f"LOCK-{uuid.uuid4().hex[:8]}",
            mode="Ocean FCL",
            origin="Mundra",
            destination="Rotterdam",
        )
        db.add(shipment)
        db.flush()
        event = TimelineEvent(
            shipment_id=shipment.id,
            stage="Draft",
            title="Lock-test event",
            occurred_at=now,
        )
        db.add(event)
        db.flush()
        queued_message = MessageQueue(
            organization_id=organization.id,
            shipment_id=shipment.id,
            timeline_event_id=event.id,
            recipient_type="customer",
            recipient_customer_id=customer.id,
            channel="email",
            recipient=customer.email,
            body_text="Lock test",
            status="queued",
            attempt_count=0,
            max_attempts=5,
            next_attempt_at=now - timedelta(seconds=1),
            created_at=now,
            updated_at=now,
        )
        db.add(queued_message)
        db.commit()
        message_id = queued_message.id

    with Session(postgres_schema_engine) as first_worker, Session(
        postgres_schema_engine
    ) as second_worker:
        first_claim = _claim_due_messages(first_worker, now, commit=False)
        second_claim = _claim_due_messages(second_worker, now)
        assert first_claim == [message_id]
        assert second_claim == []
        first_worker.rollback()

    with Session(postgres_schema_engine) as next_worker:
        retry_claim = _claim_due_messages(next_worker, now)
        assert retry_claim == [message_id]
