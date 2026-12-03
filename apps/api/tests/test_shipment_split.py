from datetime import datetime, timedelta

from app.models.container import ShipmentContainer
from app.models.shipment import Shipment
from app.models.shipment_split import ShipmentSplitWorkItem
from app.models.timeline import TimelineEvent


def _headers(token):
    return {"Authorization": f"Bearer {token}"}


def _create_shipment(client, organization, customer, reference_no):
    job = client.post(
        "/jobs",
        json={
            "organization_id": organization.id,
            "customer_id": customer.id,
            "origin": "Mundra",
            "destination": "Rotterdam",
            "transport_mode": "Ocean FCL",
            "cargo_profile": "Standard",
        },
    )
    assert job.status_code == 200, job.json()
    shipment = client.post(
        "/shipments",
        json={
            "job_id": job.json()["id"],
            "reference_no": reference_no,
            "status": "Gate-in Pending",
            "mode": "Ocean FCL",
            "origin": "Mundra",
            "destination": "Rotterdam",
            "carrier": "Example Carrier",
            "vessel": "Example Vessel",
            "voyage_no": "VOY-42",
            "container_count": 2,
            "container_type": "40HC",
            "weight": "18000 kg",
            "volume": "42 cbm",
            "commodity": "Machine parts",
            "incoterm": "FOB",
        },
    )
    assert shipment.status_code == 200, shipment.json()
    return shipment.json()["shipment"]["id"]


def _add_container(client, shipment_id, number, container_type, free_until):
    response = client.post(
        f"/shipments/{shipment_id}/containers",
        json={
            "container_number": number,
            "container_type": container_type,
            "seal_number": f"SEAL-{number}",
            "demurrage_free_until": free_until.isoformat(),
            "daily_demurrage_rate": 145.0,
            "detention_free_until": (free_until + timedelta(days=5)).isoformat(),
            "daily_detention_rate": 65.0,
            "status": "Discharged at Port",
        },
    )
    assert response.status_code == 201, response.json()
    return response.json()


def test_split_moves_existing_container_and_preserves_clocks_and_history(
    client,
    seed_data,
    db_session,
):
    parent_id = _create_shipment(
        client, seed_data["org_a"], seed_data["cust_a"], "MASTER-SPLIT-001"
    )
    deadline = datetime.utcnow() + timedelta(days=2)
    split_container = _add_container(
        client, parent_id, "SPLIT-BOX-001", "40RF", deadline
    )
    remaining_container = _add_container(
        client, parent_id, "SPLIT-BOX-002", "20GP", deadline
    )

    response = client.post(
        f"/shipments/{parent_id}/containers/{split_container['id']}/split",
        headers=_headers(seed_data["token_a"]),
        json={
            "child_reference_no": "HOUSE-SPLIT-001",
            "house_bl": "HOUSE-BL-001",
            "reason": "customs_inspection",
            "notes": "Inspection hold at port",
            "weight": "9000 kg",
            "volume": "21 cbm",
        },
    )

    assert response.status_code == 201, response.json()
    result = response.json()
    child = result["child_shipment"]
    parent = result["parent_shipment"]
    moved = result["container"]

    assert child["parent_shipment_id"] == parent_id
    assert child["reference_no"] == "HOUSE-SPLIT-001"
    assert child["bl"] == "HOUSE-BL-001"
    assert child["status"] == "Gate-in Pending"
    assert child["job_id"] == parent["job_id"]
    assert child["carrier"] == "Example Carrier"
    assert child["vessel"] == "Example Vessel"
    assert child["voyage_no"] == "VOY-42"
    assert child["origin"] == "Mundra"
    assert child["destination"] == "Rotterdam"
    assert child["commodity"] == "Machine parts"
    assert child["incoterm"] == "FOB"
    assert child["weight"] == "9000 kg"
    assert child["volume"] == "21 cbm"
    assert child["container_count"] == 1
    assert moved["id"] == split_container["id"]
    assert moved["shipment_id"] == child["id"]
    assert moved["container_number"] == split_container["container_number"]
    assert moved["demurrage_free_until"] == split_container["demurrage_free_until"]
    assert moved["detention_free_until"] == split_container["detention_free_until"]
    assert moved["daily_demurrage_rate"] == 145.0
    assert moved["daily_detention_rate"] == 65.0
    assert parent["container_count"] == 1
    assert parent["container_type"] == remaining_container["container_type"]
    assert result["work_item"]["reason"] == "customs_inspection"
    assert result["work_item"]["status"] == "Completed"
    assert result["work_item"]["requested_by_employee_id"] == seed_data["admin_a"].id

    stored_container = db_session.get(ShipmentContainer, split_container["id"])
    assert stored_container.shipment_id == child["id"]
    work_item = db_session.get(ShipmentSplitWorkItem, result["work_item"]["id"])
    assert work_item.completed_at is not None
    assert (
        db_session.query(TimelineEvent)
        .filter(TimelineEvent.shipment_id.in_([parent_id, child["id"]]))
        .count()
        >= 2
    )

    history = client.get(
        f"/shipments/{parent_id}/split-work-items",
        headers=_headers(seed_data["token_a"]),
    )
    assert history.status_code == 200
    assert [item["id"] for item in history.json()] == [work_item.id]


def test_split_rejects_moving_the_master_last_container(
    client,
    seed_data,
    db_session,
):
    parent_id = _create_shipment(
        client, seed_data["org_a"], seed_data["cust_a"], "MASTER-SPLIT-002"
    )
    only_container = _add_container(
        client,
        parent_id,
        "SPLIT-ONLY-001",
        "40HC",
        datetime.utcnow() + timedelta(days=3),
    )

    response = client.post(
        f"/shipments/{parent_id}/containers/{only_container['id']}/split",
        headers=_headers(seed_data["token_a"]),
        json={
            "child_reference_no": "HOUSE-SPLIT-002",
            "house_bl": "HOUSE-BL-002",
            "reason": "partial_gate_in",
        },
    )

    assert response.status_code == 409
    assert db_session.query(Shipment).filter(
        Shipment.reference_no == "HOUSE-SPLIT-002"
    ).first() is None
    assert db_session.get(ShipmentContainer, only_container["id"]).shipment_id == parent_id
    assert (
        db_session.query(ShipmentSplitWorkItem)
        .filter(ShipmentSplitWorkItem.parent_shipment_id == parent_id)
        .count()
        == 0
    )


def test_split_and_history_require_auth_and_are_tenant_scoped(
    client,
    seed_data,
):
    parent_id = _create_shipment(
        client, seed_data["org_b"], seed_data["cust_b"], "MASTER-SPLIT-003"
    )
    container = _add_container(
        client,
        parent_id,
        "SPLIT-FOREIGN-001",
        "40HC",
        datetime.utcnow() + timedelta(days=3),
    )
    _add_container(
        client,
        parent_id,
        "SPLIT-FOREIGN-002",
        "20GP",
        datetime.utcnow() + timedelta(days=4),
    )
    url = f"/shipments/{parent_id}/containers/{container['id']}/split"
    payload = {
        "child_reference_no": "HOUSE-SPLIT-003",
        "house_bl": "HOUSE-BL-003",
        "reason": "rollover",
    }

    unauthenticated = client.post(url, json=payload)
    foreign_tenant = client.post(
        url,
        json=payload,
        headers=_headers(seed_data["token_a"]),
    )
    unauthenticated_history = client.get(
        f"/shipments/{parent_id}/split-work-items"
    )
    history = client.get(
        f"/shipments/{parent_id}/split-work-items",
        headers=_headers(seed_data["token_a"]),
    )

    assert unauthenticated.status_code == 401
    assert foreign_tenant.status_code == 404
    assert unauthenticated_history.status_code == 401
    assert history.status_code == 404
