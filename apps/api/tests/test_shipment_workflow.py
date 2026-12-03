from datetime import datetime, timedelta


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


def _upload_and_verify_document(client, shipment_id, doc_type):
    created = client.post(
        f"/shipments/{shipment_id}/documents",
        json={
            "name": f"{doc_type.lower().replace(' ', '-')}.pdf",
            "doc_type": doc_type,
            "file_url": f"https://files.example.test/{doc_type.lower().replace(' ', '-')}.pdf",
        },
    )
    assert created.status_code == 201
    assert created.json()["status"] == "Received"
    reviewed = client.patch(
        f"/shipments/{shipment_id}/documents/{created.json()['id']}",
        json={"status": "Verified"},
    )
    assert reviewed.status_code == 200
    return reviewed.json()


def test_shipment_lifecycle_requires_customs_clearance(client, seed_data):
    shipment_id = _create_shipment(client, seed_data, "LIFECYCLE-001")
    headers = {"Authorization": f"Bearer {seed_data['token_a']}"}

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

    checklist = client.get(
        f"/shipments/{shipment_id}/customs/checklist"
    )
    assert checklist.status_code == 200
    assert checklist.json()["direction"] == "Import"
    assert checklist.json()["missing_documents"] == [
        "Commercial Invoice",
        "Packing List",
        "Bill of Lading",
        "Certificate of Origin",
    ]

    for doc_type in (
        "Commercial Invoice",
        "Packing List",
        "Bill of Lading",
        "Certificate of Origin",
    ):
        _upload_and_verify_document(client, shipment_id, doc_type)

    tariff = client.post(
        "/customs/tariffs",
        json={
            "country_code": "IN",
            "hs_code": "123456",
            "description": "Test machinery",
            "bcd_rate_percent": "10",
            "gst_rate_percent": "18",
            "cess_rate_percent": "2",
        },
    )
    assert tariff.status_code == 201
    assert client.get(
        "/customs/tariffs",
        params={"country_code": "IN", "hs_code": "123456"},
    ).json()[0]["description"] == "Test machinery"

    calculation = client.post(
        f"/shipments/{shipment_id}/customs/duty-lines",
        json={"hs_code": "123456", "assessable_value": "10000.00"},
    )
    assert calculation.status_code == 201
    assert calculation.json()["estimated_duty_amount"] == 3216
    assert calculation.json()["duties_matched"] is False
    calculated_line = calculation.json()["line_items"][0]
    assert calculated_line["bcd_amount"] == 1000
    assert calculated_line["cess_amount"] == 200
    assert calculated_line["gst_amount"] == 2016

    still_mismatched = client.patch(
        f"/shipments/{shipment_id}/status", json={"status": "Cleared"}
    )
    assert still_mismatched.status_code == 409

    challan = client.post(
        f"/shipments/{shipment_id}/documents/extract",
        json={
            "name": "customs-challan.txt",
            "doc_type": "Customs Challan",
            "file_url": "https://files.example.test/customs-challan.txt",
            "extracted_text": "Total Duty: INR 3216.00",
        },
        headers=headers,
    )
    assert challan.status_code == 201
    assert challan.json()["updated_customs_fields"] == ["duty_amount"]
    assert challan.json()["document"]["status"] == "Received"
    assert client.get(
        f"/shipments/{shipment_id}/customs/duty-lines"
    ).json()["duties_matched"] is True
    shipment_details = client.get(f"/shipments/{shipment_id}").json()
    assert shipment_details["customs_checklist"]["ready"] is True
    assert shipment_details["customs"]["duties_matched"] is True
    assert shipment_details["customs"]["estimated_duty_amount"] == 3216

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
    headers = {"Authorization": f"Bearer {seed_data['token_a']}"}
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
        headers=headers,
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
        headers=headers,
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
        headers=headers,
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
            "doc_type": "Shipping Bill",
            "file_url": "https://files.example.test/unknown.txt",
            "extracted_text": "This document has no known labels.",
        },
        headers={"Authorization": f"Bearer {seed_data['token_a']}"},
    )
    assert response.status_code == 422
    documents = client.get(f"/shipments/{shipment_id}/documents")
    assert documents.status_code == 200
    assert documents.json() == []


def test_export_checklist_and_tariff_validation(client, seed_data):
    shipment_id = _create_shipment(client, seed_data, "EXPORT-CHECKLIST-001")
    clearance = client.post(
        f"/shipments/{shipment_id}/customs",
        json={"filing_type": "Export", "port_code": "INNSA1"},
    )
    assert clearance.status_code == 201

    checklist = client.get(
        f"/shipments/{shipment_id}/customs/checklist"
    )
    assert checklist.status_code == 200
    assert checklist.json()["direction"] == "Export"
    assert checklist.json()["missing_documents"] == [
        "Commercial Invoice",
        "Packing List",
        "Shipping Bill",
        "Certificate of Origin",
    ]

    for doc_type in (
        "Commercial Invoice",
        "Packing List",
        "Shipping Bill",
        "Certificate of Origin",
    ):
        _upload_and_verify_document(client, shipment_id, doc_type)

    assert client.get(
        f"/shipments/{shipment_id}/customs/checklist"
    ).json()["ready"] is True

    invalid_tariff = client.post(
        "/customs/tariffs",
        json={
            "country_code": "IN",
            "hs_code": "bad-code",
            "description": "Invalid",
            "bcd_rate_percent": 10,
            "gst_rate_percent": 18,
            "cess_rate_percent": 2,
        },
    )
    assert invalid_tariff.status_code == 422


def test_tracking_webhook_authentication_and_replay_safe_clock_updates(
    client,
    seed_data,
    monkeypatch,
):
    endpoint = "/api/v1/integrations/tracking/webhook"
    monkeypatch.delenv("TRACKING_WEBHOOK_SECRET", raising=False)
    disabled = client.post(endpoint, json={})
    assert disabled.status_code == 503

    secret = "test-tracking-webhook-secret"
    monkeypatch.setenv("TRACKING_WEBHOOK_SECRET", secret)
    unauthorized = client.post(endpoint, json={}, headers={
        "X-Tracking-Webhook-Secret": "wrong-secret",
    })
    assert unauthorized.status_code == 401

    shipment_id = _create_shipment(
        client,
        seed_data,
        "TRACKING-001",
        status="Cleared",
    )
    container_response = client.post(
        f"/shipments/{shipment_id}/containers",
        json={
            "container_number": "TRACK-BOX-001",
            "free_days": 5,
            "detention_free_days": 1,
            "daily_demurrage_rate": 10,
            "daily_detention_rate": 20,
        },
    )
    assert container_response.status_code == 201
    occurred = datetime.utcnow().replace(microsecond=0)

    gate_in = {
        "provider": "project44",
        "event_id": "event-gate-in-1",
        "shipment_reference": "TRACKING-001",
        "container_number": "TRACK-BOX-001",
        "event_code": "GTIN",
        "event_name": "Gate-In",
        "event_time": (occurred - timedelta(days=15)).isoformat(),
        "location": "JNPT",
    }
    first = client.post(
        endpoint,
        json=gate_in,
        headers={"X-Tracking-Webhook-Secret": secret},
    )
    assert first.status_code == 200
    assert first.json()["events"][0]["normalized_event"] == "gate_in"
    assert first.json()["events"][0]["shipment_status"] == "Gate-in Pending"
    replay = client.post(
        endpoint,
        json=gate_in,
        headers={"X-Tracking-Webhook-Secret": secret},
    )
    assert replay.status_code == 200
    assert replay.json()["events"][0]["duplicate"] is True

    departure = client.post(
        endpoint,
        json={
            "provider": "project44",
            "data": {
                "eventId": "event-vessel-departure-1",
                "shipmentReference": "TRACKING-001",
                "containerNumber": "TRACK-BOX-001",
                "eventCode": "DEPA",
                "eventDateTime": (occurred - timedelta(days=14)).isoformat(),
            },
        },
        headers={"X-Tracking-Webhook-Secret": secret},
    )
    assert departure.status_code == 200
    assert departure.json()["events"][0]["shipment_status"] == "In Transit"

    event_time = occurred - timedelta(days=10)
    batch = client.post(
        endpoint,
        json={
            "provider": "custom-scraper",
            "events": [
                {
                    "event_id": "event-discharged-1",
                    "shipment_reference": "TRACKING-001",
                    "container_number": "TRACK-BOX-001",
                    "event_type": "Discharged",
                    "occurred_at": event_time.isoformat(),
                },
                {
                    "event_id": "event-gate-out-1",
                    "container_number": "TRACK-BOX-001",
                    "event_code": "GTOT",
                    "event_time": (occurred - timedelta(days=3)).isoformat(),
                },
                {
                    "event_id": "event-empty-returned-1",
                    "container_number": "TRACK-BOX-001",
                    "status": "Empty Returned",
                    "timestamp": (occurred - timedelta(hours=12)).isoformat(),
                },
            ],
        },
        headers={"X-Tracking-Webhook-Secret": secret},
    )
    assert batch.status_code == 200
    assert batch.json()["count"] == 3
    assert batch.json()["events"][-1]["normalized_event"] == "empty_returned"
    assert batch.json()["events"][-1]["shipment_status"] == "At Port"
    queued = client.get("/work-queue")
    assert queued.status_code == 200
    discharge_task = next(
        task for task in queued.json()["tasks"]
        if task["shipment_id"] == shipment_id
        and task["task_type"] == "customs_filing_pending"
    )
    assert "Verify required documents" in discharge_task["detail"]

    timeline = client.get(f"/shipments/{shipment_id}/timeline")
    assert timeline.status_code == 200
    assert len(timeline.json()) == 5
    assert all(
        event["actor"] == "system:tracking_webhook"
        for event in timeline.json()
    )

    containers = client.get(f"/shipments/{shipment_id}/containers").json()
    tracked = containers[0]
    assert tracked["discharge_date"] == event_time.isoformat()
    assert tracked["gated_out_date"] == (
        occurred - timedelta(days=3)
    ).isoformat()
    assert tracked["empty_return_date"] == (
        occurred - timedelta(hours=12)
    ).isoformat()
    assert tracked["status"] == "Returned Empty"
    assert tracked["demurrage_penalty_exposure"] == 20
    assert tracked["detention_penalty_exposure"] == 40
