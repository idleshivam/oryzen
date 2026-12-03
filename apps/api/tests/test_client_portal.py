from datetime import date, datetime, timedelta

from app.models.client_portal import EmailDigestDelivery, ShipmentShareToken
from app.models.container import ShipmentContainer
from app.models.customs import CustomsClearance
from app.models.document import ShipmentDocument
from app.models.job import Job
from app.models.shipment import Shipment
from app.models.timeline import TimelineEvent
from app.services.email_digest import build_digest_content, send_daily_status_digests


def _create_shipment(
    db_session,
    organization_id,
    customer_id,
    reference_no,
    status="In Transit",
):
    job = Job(
        organization_id=organization_id,
        customer_id=customer_id,
        origin="Mumbai, India",
        destination="Hamburg, Germany",
        transport_mode="Ocean FCL",
        cargo_profile="Standard",
    )
    db_session.add(job)
    db_session.flush()
    shipment = Shipment(
        job_id=job.id,
        reference_no=reference_no,
        status=status,
        mode="Ocean FCL",
        origin=job.origin,
        destination=job.destination,
    )
    db_session.add(shipment)
    db_session.flush()
    return shipment


def test_tracking_link_is_private_hashed_and_public_data_is_curated(
    client,
    db_session,
    seed_data,
):
    shipment = _create_shipment(
        db_session,
        seed_data["org_a"].id,
        seed_data["cust_a"].id,
        "PORTAL-PRIVATE-001",
    )
    now = datetime.utcnow()
    db_session.add_all(
        [
            CustomsClearance(
                shipment_id=shipment.id,
                filing_type="Import",
                status="Out of Charge",
                duty_paid_at=now,
                out_of_charge_at=now,
            ),
            ShipmentDocument(
                shipment_id=shipment.id,
                name="out-of-charge.pdf",
                doc_type="Out of Charge",
                file_url="https://files.example.test/out-of-charge.pdf",
                status="Verified",
            ),
            ShipmentDocument(
                shipment_id=shipment.id,
                name="invoice.pdf",
                doc_type="Commercial Invoice",
                file_url="https://files.example.test/invoice.pdf",
                status="Approved",
            ),
            ShipmentDocument(
                shipment_id=shipment.id,
                name="pending-entry.pdf",
                doc_type="Bill of Entry",
                file_url="https://files.example.test/pending-entry.pdf",
                status="Pending",
            ),
            TimelineEvent(
                shipment_id=shipment.id,
                stage="In Transit",
                title="PRIVATE INTERNAL NOTE",
                description="DO NOT SHOW THIS INTERNAL DESCRIPTION",
                location="Private warehouse",
                actor="employee",
                occurred_at=now - timedelta(hours=2),
            ),
            TimelineEvent(
                shipment_id=shipment.id,
                stage="In Transit",
                title="Vessel departure recorded",
                description="Private carrier payload",
                location="Singapore",
                actor="system:tracking_webhook",
                occurred_at=now - timedelta(hours=1),
            ),
            ShipmentContainer(
                shipment_id=shipment.id,
                container_number="PORTAL-BOX-001",
                status="Onboard Vessel",
            ),
        ]
    )
    db_session.commit()

    headers = {"Authorization": f"Bearer {seed_data['token_a']}"}
    created = client.post(
        f"/shipments/{shipment.id}/tracking-link",
        json={"expires_in_days": 10},
        headers=headers,
    )
    assert created.status_code == 201
    raw_token = created.json()["token"]
    assert created.headers["cache-control"] == "no-store"
    assert created.json()["tracking_path"] == f"/track/{raw_token}"

    stored = (
        db_session.query(ShipmentShareToken)
        .filter(ShipmentShareToken.shipment_id == shipment.id)
        .one()
    )
    assert stored.token_hash != raw_token
    assert len(stored.token_hash) == 64

    public = client.get(f"/public/tracking/{raw_token}")
    assert public.status_code == 200
    assert public.headers["cache-control"] == "no-store, private"
    result = public.json()
    assert result["reference_no"] == shipment.reference_no
    assert result["current_location"] == "Singapore"
    assert [item["title"] for item in result["milestones"]] == [
        "Shipment stage: In Transit",
        "Vessel departure recorded",
    ]
    assert result["customs_documents"] == [
        {
            "name": "out-of-charge.pdf",
            "doc_type": "Out of Charge",
            "file_url": "https://files.example.test/out-of-charge.pdf",
        }
    ]
    assert result["containers"][0]["container_number"] == "PORTAL-BOX-001"
    assert "PRIVATE INTERNAL NOTE" not in public.text
    assert "DO NOT SHOW THIS INTERNAL DESCRIPTION" not in public.text
    assert "Private warehouse" not in public.text
    assert "invoice.pdf" not in public.text
    assert "pending-entry.pdf" not in public.text


def test_tracking_links_are_tenant_scoped_expiring_and_revocable(
    client,
    db_session,
    seed_data,
):
    shipment = _create_shipment(
        db_session,
        seed_data["org_b"].id,
        seed_data["cust_b"].id,
        "PORTAL-TENANT-001",
    )
    db_session.commit()
    headers = {"Authorization": f"Bearer {seed_data['token_a']}"}

    cross_tenant = client.post(
        f"/shipments/{shipment.id}/tracking-link",
        json={},
        headers=headers,
    )
    assert cross_tenant.status_code == 404

    unauthorized = client.post(
        f"/shipments/{shipment.id}/tracking-link",
        json={},
    )
    assert unauthorized.status_code == 401

    owned = _create_shipment(
        db_session,
        seed_data["org_a"].id,
        seed_data["cust_a"].id,
        "PORTAL-EXPIRY-001",
    )
    db_session.commit()
    first = client.post(
        f"/shipments/{owned.id}/tracking-link",
        json={"expires_in_days": 1},
        headers=headers,
    )
    second = client.post(
        f"/shipments/{owned.id}/tracking-link",
        json={},
        headers=headers,
    )
    assert first.status_code == 201
    assert second.status_code == 201
    assert client.get(
        f"/public/tracking/{first.json()['token']}"
    ).status_code == 404
    assert client.get(
        f"/public/tracking/{second.json()['token']}"
    ).status_code == 200

    active_share = (
        db_session.query(ShipmentShareToken)
        .filter(
            ShipmentShareToken.shipment_id == owned.id,
            ShipmentShareToken.revoked_at.is_(None),
        )
        .one()
    )
    active_share.expires_at = datetime.utcnow() - timedelta(seconds=1)
    db_session.commit()
    assert client.get(
        f"/public/tracking/{second.json()['token']}"
    ).status_code == 404

    revoke = client.delete(
        f"/shipments/{owned.id}/tracking-link",
        headers=headers,
    )
    assert revoke.status_code == 204
    assert client.get(
        f"/public/tracking/{second.json()['token']}"
    ).status_code == 404


def test_digest_contains_deadlines_and_holds_and_sends_per_tenant_once(
    db_session,
    seed_data,
    monkeypatch,
):
    now = datetime.utcnow().replace(microsecond=0)
    shipment = _create_shipment(
        db_session,
        seed_data["org_a"].id,
        seed_data["cust_a"].id,
        "DIGEST-ORG-A-001",
        status="Customs Filing Pending",
    )
    db_session.add_all(
        [
            CustomsClearance(
                shipment_id=shipment.id,
                filing_type="Import",
                status="Filed",
                duty_amount=125,
            ),
            ShipmentContainer(
                shipment_id=shipment.id,
                container_number="DIGEST-BOX-001",
                demurrage_free_until=now - timedelta(days=1),
                daily_demurrage_rate=20,
                detention_free_until=now + timedelta(hours=24),
                daily_detention_rate=15,
            ),
            ShipmentContainer(
                shipment_id=shipment.id,
                container_number="DIGEST-BOX-NEAR",
                detention_free_until=now + timedelta(hours=47, minutes=59),
            ),
            ShipmentContainer(
                shipment_id=shipment.id,
                container_number="DIGEST-BOX-48H",
                detention_free_until=now + timedelta(hours=48),
            ),
        ]
    )
    db_session.commit()

    subject, plain_text, html_content = build_digest_content(
        db_session,
        seed_data["org_a"].id,
        date(2026, 12, 3),
        now=now,
    )
    assert "Daily shipment status digest" in subject
    assert "DIGEST-ORG-A-001" in plain_text
    assert "Demurrage overdue" in plain_text
    assert "Detention expires at" in plain_text
    assert "DIGEST-BOX-NEAR" in plain_text
    assert "DIGEST-BOX-48H" not in plain_text
    assert "Assessed customs duty is unpaid" in plain_text
    assert "Documents pending" in plain_text
    assert "DIGEST-ORG-A-001" in html_content

    deliveries = []

    def fake_send(recipient, email_subject, text_content, html_content):
        deliveries.append(
            (recipient, email_subject, text_content, html_content)
        )

    monkeypatch.setattr("app.services.email_digest._send_email", fake_send)
    digest_date = date(2026, 12, 3)
    first_run = send_daily_status_digests(db_session, digest_date)
    assert first_run == {"sent": 2, "skipped": 0, "failed": 0}
    assert {delivery[0] for delivery in deliveries} == {
        "alice@oryzen.com",
        "charlie@competitor.com",
    }
    org_a_message = next(
        delivery for delivery in deliveries if delivery[0] == "alice@oryzen.com"
    )
    org_b_message = next(
        delivery
        for delivery in deliveries
        if delivery[0] == "charlie@competitor.com"
    )
    assert "DIGEST-ORG-A-001" in org_a_message[2]
    assert "DIGEST-ORG-A-001" not in org_b_message[2]

    second_run = send_daily_status_digests(db_session, digest_date)
    assert second_run == {"sent": 0, "skipped": 2, "failed": 0}
    assert len(deliveries) == 2
    assert (
        db_session.query(EmailDigestDelivery)
        .filter(EmailDigestDelivery.status == "sent")
        .count()
        == 2
    )
