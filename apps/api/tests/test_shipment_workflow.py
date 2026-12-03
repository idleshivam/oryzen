from datetime import datetime


def _create_shipment(client, seed_data, reference_no, status="Draft"):
    job_response = client.post(
        "/jobs",
        json={
            "organization_id": seed_data["org_a"].id,
            "customer_id": seed_data["cust_a"].id,
            "origin": "Mumbai, India",
            "destination": "Hamburg, Germany",
            "transport_mode": "Ocean FCL",
            "cargo_profile": "Standard",
        },
    )
    assert job_response.status_code == 200
    response = client.post(
        "/shipments",
        json={
            "job_id": job_response.json()["id"],
            "reference_no": reference_no,
            "status": status,
            "mode": "Ocean FCL",
            "origin": "Mumbai, India",
            "destination": "Hamburg, Germany",
        },
    )
    assert response.status_code == 200
    return response.json()["shipment"]["id"]


def test_shipment_lifecycle_requires_customs_clearance(client, seed_data):
    shipment_id = _create_shipment(client, seed_data, "LIFECYCLE-001")

    skipped_status = client.patch(
        f"/shipments/{shipment_id}/status", json={"status": "In Transit"}
    )
    assert skipped_status.status_code == 409
    assert skipped_status.json()["detail"]["allowed_transitions"] == [
        "Customs Filing Pending"
    ]

    filing = client.patch(
        f"/shipments/{shipment_id}/status",
        json={"status": "Customs Filing Pending"},
    )
    assert filing.status_code == 200

    customs = client.post(
        f"/shipments/{shipment_id}/customs",
        json={
            "filing_type": "Import",
            "port_code": "INNSA1",
            "status": "Filed",
            "duty_amount": 1200,
        },
    )
    assert customs.status_code == 201

    blocked_clearance = client.patch(
        f"/shipments/{shipment_id}/status", json={"status": "Cleared"}
    )
    assert blocked_clearance.status_code == 409

    paid_at = datetime.utcnow().isoformat()
    cleared_customs = client.patch(
        f"/shipments/{shipment_id}/customs",
        json={
            "status": "Out of Charge",
            "duty_paid_at": paid_at,
            "out_of_charge_at": paid_at,
        },
    )
    assert cleared_customs.status_code == 200

    for next_status in ("Cleared", "Gate-in Pending", "In Transit", "Delivered"):
        response = client.patch(
            f"/shipments/{shipment_id}/status", json={"status": next_status}
        )
        assert response.status_code == 200
        assert response.json()["status"] == next_status

    timeline = client.get(f"/shipments/{shipment_id}/timeline")
    assert timeline.status_code == 200
    assert [event["stage"] for event in timeline.json()] == [
        "Customs Filing Pending",
        "Cleared",
        "Gate-in Pending",
        "In Transit",
        "Delivered",
    ]


def test_work_queue_returns_and_filters_actionable_tasks(client, seed_data):
    shipment_id = _create_shipment(
        client, seed_data, "QUEUE-001", status="Gate-in Pending"
    )
    customs = client.post(
        f"/shipments/{shipment_id}/customs",
        json={
            "filing_type": "Import",
            "port_code": "INNSA1",
            "status": "Assessment Complete",
            "duty_amount": 750,
        },
    )
    assert customs.status_code == 201

    unassigned = client.get(
        "/work-queue", params={"employee_id": seed_data["ops_a"].id}
    )
    assert unassigned.status_code == 200
    assert unassigned.json()["count"] == 0

    assigned = client.post(
        f"/shipments/{shipment_id}/assign",
        json={
            "employee_id": seed_data["ops_a"].id,
            "assigned_by": seed_data["admin_a"].id,
        },
    )
    assert assigned.status_code == 200

    queue = client.get(
        "/work-queue", params={"employee_id": seed_data["ops_a"].id}
    )
    assert queue.status_code == 200
    tasks = queue.json()["tasks"]
    assert {task["task_type"] for task in tasks} == {
        "customs_duty_unpaid",
        "gate_in_pending",
    }

    filtered = client.get(
        "/work-queue",
        params={
            "employee_id": seed_data["ops_a"].id,
            "task_type": "customs_duty_unpaid",
        },
    )
    assert filtered.status_code == 200
    assert filtered.json()["count"] == 1
    assert filtered.json()["tasks"][0]["action"] == "Customs duty unpaid"


def test_document_extraction_populates_shipment_and_customs(client, seed_data):
    shipment_id = _create_shipment(client, seed_data, "DOCUMENT-001")
    bill_of_lading = client.post(
        f"/shipments/{shipment_id}/documents/extract",
        json={
            "name": "bill-of-lading.txt",
            "doc_type": "Bill of Lading",
            "file_url": "https://files.example.test/bill-of-lading.txt",
            "extracted_text": (
                "Bill of Lading No: BL-2026-77\n"
                "Carrier: Ocean Carrier\n"
                "Vessel: MV Example\n"
                "Voyage No: V-42\n"
                "Container Count: 2\n"
                "Gross Weight: 12000 kg\n"
            ),
        },
    )
    assert bill_of_lading.status_code == 201
    assert bill_of_lading.json()["updated_shipment_fields"] == [
        "bl",
        "carrier",
        "container_count",
        "vessel",
        "voyage_no",
        "weight",
    ]

    invoice = client.post(
        f"/shipments/{shipment_id}/documents/extract",
        json={
            "name": "commercial-invoice.txt",
            "doc_type": "Commercial Invoice",
            "file_url": "https://files.example.test/commercial-invoice.txt",
            "extracted_text": (
                "Description of Goods: Cotton fiber\n"
                "Incoterm: FOB\n"
                "Volume: 20 CBM\n"
            ),
        },
    )
    assert invoice.status_code == 201
    shipment = client.get(f"/shipments/{shipment_id}").json()
    assert shipment["bl"] == "BL-2026-77"
    assert shipment["container_count"] == 2
    assert shipment["commodity"] == "Cotton fiber"
    assert shipment["incoterm"] == "FOB"

    shipping_bill = client.post(
        f"/shipments/{shipment_id}/documents/extract",
        json={
            "name": "shipping-bill.txt",
            "doc_type": "Shipping Bill",
            "file_url": "https://files.example.test/shipping-bill.txt",
            "extracted_text": (
                "Shipping Bill No: SB-2026-991\n"
                "Filing Date: 2026-11-18\n"
                "Port Code: INNSA1\n"
                "Assessable Value: INR 250000\n"
            ),
        },
    )
    assert shipping_bill.status_code == 201
    customs = client.get(f"/shipments/{shipment_id}/customs")
    assert customs.status_code == 200
    assert customs.json()["filing_type"] == "Export"
    assert customs.json()["document_number"] == "SB-2026-991"
    assert customs.json()["assessable_value"] == 250000


def test_document_extraction_rejects_unrecognized_text_without_saving(client, seed_data):
    shipment_id = _create_shipment(client, seed_data, "DOCUMENT-002")
    response = client.post(
        f"/shipments/{shipment_id}/documents/extract",
        json={
            "name": "unknown.txt",
            "doc_type": "Commercial Invoice",
            "file_url": "https://files.example.test/unknown.txt",
            "extracted_text": "This document has no known labels.",
        },
    )
    assert response.status_code == 422
    documents = client.get(f"/shipments/{shipment_id}/documents")
    assert documents.status_code == 200
    assert documents.json() == []
