import json

from app.models.document import ShipmentDocument
from app.services import document_discrepancy


AUTH_HEADERS = "Authorization"


def _create_shipment(client, seed_data, reference_no):
    job = client.post(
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
    assert job.status_code == 200
    response = client.post(
        "/shipments",
        json={
            "job_id": job.json()["id"],
            "reference_no": reference_no,
            "status": "Draft",
            "mode": "Ocean FCL",
            "origin": "Mumbai, India",
            "destination": "Hamburg, Germany",
        },
    )
    assert response.status_code == 200
    return response.json()["shipment"]["id"]


def _headers(seed_data):
    return {
        AUTH_HEADERS: f"Bearer {seed_data['token_a']}",
    }


def _extract_document(client, shipment_id, seed_data, doc_type):
    return client.post(
        f"/shipments/{shipment_id}/documents/extract",
        json={
            "name": f"{doc_type.lower().replace(' ', '-')}.txt",
            "doc_type": doc_type,
            "file_url": f"https://files.example.test/{doc_type.lower().replace(' ', '-')}.txt",
            "extracted_text": (
                "The shipment contains cotton fiber with declared weight "
                "of 12000 kilograms."
            ),
        },
        headers=_headers(seed_data),
    )


def _facts(doc_type, extracted_text):
    weight = "11800 kg" if doc_type == "Packing List" else "12000 kg"
    return {
        "total_weight": weight,
        "hts_codes": ["520100"],
        "package_count": "100 bales",
        "consignee_name": "Acme Importers",
        "consignee_address": "1 Example Road, Hamburg",
        "line_items": [
            {
                "line_reference": "1",
                "description": "Cotton fiber",
                "hts_code": "520100",
                "quantity": "100 bales",
            }
        ],
    }


def _finding():
    return {
        "field": "total_weight",
        "severity": "high",
        "line_reference": "Total",
        "explanation": "The Packing List weight differs from the other documents.",
        "confidence": 0.96,
        "document_values": [
            {"doc_type": "Bill of Lading", "value": "12000 kg"},
            {"doc_type": "Packing List", "value": "11800 kg"},
        ],
    }


def test_extracts_three_documents_and_persists_flagged_comparison(
    client,
    db_session,
    seed_data,
    monkeypatch,
):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setattr(
        document_discrepancy,
        "extract_document_facts",
        _facts,
    )
    monkeypatch.setattr(
        document_discrepancy,
        "compare_document_facts",
        lambda facts: {
            "summary": "Weight discrepancy found.",
            "discrepancies": [_finding()],
        },
    )
    shipment_id = _create_shipment(client, seed_data, "DISCREPANCY-001")

    for doc_type in ("Bill of Lading", "Commercial Invoice"):
        response = _extract_document(client, shipment_id, seed_data, doc_type)
        assert response.status_code == 201
        assert response.json()["discrepancy_analysis"]["status"] == "pending"

    final = _extract_document(client, shipment_id, seed_data, "Packing List")
    assert final.status_code == 201
    assert final.json()["discrepancy_analysis"]["status"] == "flagged"
    assert final.json()["discrepancy_analysis"]["findings"] == [_finding()]

    saved_documents = (
        db_session.query(ShipmentDocument)
        .filter(ShipmentDocument.shipment_id == shipment_id)
        .all()
    )
    assert len(saved_documents) == 3
    assert all(document.extracted_data for document in saved_documents)
    assert all(
        "Gross Weight: 12000 kg" not in str(document.extracted_data)
        for document in saved_documents
    )

    report = client.get(
        f"/shipments/{shipment_id}/documents/discrepancies",
        headers=_headers(seed_data),
    )
    assert report.status_code == 200
    assert report.json()["status"] == "flagged"
    assert report.json()["document_ids"] == sorted(
        document.id for document in saved_documents
    )

    replacement = client.post(
        f"/shipments/{shipment_id}/documents",
        json={
            "name": "replacement-packing-list.pdf",
            "doc_type": "Packing List",
            "file_url": "https://files.example.test/replacement-packing-list.pdf",
        },
    )
    assert replacement.status_code == 201
    refreshed = client.get(
        f"/shipments/{shipment_id}/documents/discrepancies",
        headers=_headers(seed_data),
    )
    assert refreshed.status_code == 200
    assert refreshed.json()["status"] == "pending"
    assert refreshed.json()["missing_document_types"] == ["Packing List"]


def test_documents_with_no_findings_are_reported_clear(
    client,
    seed_data,
    monkeypatch,
):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setattr(document_discrepancy, "extract_document_facts", _facts)
    monkeypatch.setattr(
        document_discrepancy,
        "compare_document_facts",
        lambda facts: {
            "summary": "No supported discrepancies found.",
            "discrepancies": [],
        },
    )
    shipment_id = _create_shipment(client, seed_data, "DISCREPANCY-002")

    for doc_type in ("Bill of Lading", "Commercial Invoice", "Packing List"):
        response = _extract_document(client, shipment_id, seed_data, doc_type)
        assert response.status_code == 201

    report = response.json()["discrepancy_analysis"]
    assert report["status"] == "clear"
    assert report["findings"] == []


def test_gemini_unavailable_can_be_retried_and_endpoints_are_tenant_scoped(
    client,
    seed_data,
    monkeypatch,
):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    shipment_id = _create_shipment(client, seed_data, "DISCREPANCY-003")
    extracted = _extract_document(client, shipment_id, seed_data, "Bill of Lading")
    assert extracted.status_code == 201
    assert extracted.json()["discrepancy_analysis"]["status"] == "unavailable"
    document_id = extracted.json()["document"]["id"]

    no_auth = client.get(
        f"/shipments/{shipment_id}/documents/discrepancies",
    )
    assert no_auth.status_code == 401
    other_tenant = client.get(
        f"/shipments/{shipment_id}/documents/discrepancies",
        headers={"Authorization": f"Bearer {seed_data['token_b']}"},
    )
    assert other_tenant.status_code == 404

    monkeypatch.setattr(document_discrepancy, "extract_document_facts", _facts)
    retry = client.post(
        f"/shipments/{shipment_id}/documents/{document_id}/discrepancies/retry",
        json={"extracted_text": "Gross Weight: 12000 kg"},
        headers=_headers(seed_data),
    )
    assert retry.status_code == 200
    assert retry.json()["status"] == "pending"
    assert retry.json()["missing_document_types"] == [
        "Commercial Invoice",
        "Packing List",
    ]


def test_gemini_client_uses_api_key_header_and_structured_output(
    monkeypatch,
):
    facts = _facts("Packing List", "")
    response_body = json.dumps(
        {
            "candidates": [
                {
                    "content": {
                        "parts": [{"text": json.dumps(facts)}],
                    }
                }
            ]
        }
    ).encode()
    monkeypatch.setenv("GEMINI_API_KEY", "test-key-not-a-real-credential")

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            return False

        def read(self, size):
            assert size == document_discrepancy.MAX_GEMINI_RESPONSE_BYTES + 1
            return response_body

    def fake_urlopen(request, timeout):
        assert timeout == 45
        assert request.get_header("X-goog-api-key") == "test-key-not-a-real-credential"
        request_payload = json.loads(request.data)
        assert (
            request_payload["generationConfig"]["responseMimeType"]
            == "application/json"
        )
        assert request_payload["generationConfig"]["responseJsonSchema"] == (
            document_discrepancy.FACTS_JSON_SCHEMA
        )
        assert "test OCR text" in request_payload["contents"][0]["parts"][0]["text"]
        return FakeResponse()

    monkeypatch.setattr(document_discrepancy, "urlopen", fake_urlopen)
    extracted = document_discrepancy.extract_document_facts(
        "Packing List",
        "test OCR text",
    )
    assert extracted == facts
