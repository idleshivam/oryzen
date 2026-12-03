from datetime import datetime, timedelta


def _create_test_shipment(client, seed_data, ref_no="TEST-FIN-SHP-01"):
    job_payload = {
        "organization_id": seed_data["org_a"].id,
        "customer_id": seed_data["cust_a"].id,
        "origin": "Qingdao, China",
        "destination": "Nhava Sheva, India",
        "transport_mode": "Ocean FCL",
        "cargo_profile": "Standard",
    }
    job_res = client.post("/jobs", json=job_payload)
    job_id = job_res.json()["id"]

    shp_payload = {
        "job_id": job_id,
        "reference_no": ref_no,
        "status": "In Transit",
        "mode": "Ocean FCL",
        "origin": "Qingdao, China",
        "destination": "Nhava Sheva, India",
    }
    shp_res = client.post("/shipments", json=shp_payload)
    return shp_res.json()["shipment"]["id"]


def test_customs_clearance_lifecycle(client, seed_data):
    """Tests full CHA Customs Clearance workflow (Draft -> Filing -> Duty Paid -> OOC)."""
    shipment_id = _create_test_shipment(client, seed_data, "TEST-CHA-001")

    # 1. File customs
    customs_payload = {
        "filing_type": "Import",
        "document_number": "BOE-2024-887412",
        "port_code": "INNSA1",
        "customs_house": "Jawaharlal Nehru Custom House (JNCH)",
        "status": "Filed",
        "assessable_value": 45000.0,
        "duty_amount": 8100.0,
        "remarks": "Priority clearance requested for raw materials",
    }
    res = client.post(f"/shipments/{shipment_id}/customs", json=customs_payload)
    assert res.status_code == 201
    assert res.json()["document_number"] == "BOE-2024-887412"

    # 2. Update to Duty Paid
    patch_payload = {
        "status": "Duty Paid",
        "duty_paid_at": datetime.utcnow().isoformat(),
    }
    patch_res = client.patch(f"/shipments/{shipment_id}/customs", json=patch_payload)
    assert patch_res.status_code == 200
    assert patch_res.json()["status"] == "Duty Paid"

    # 3. Verify customs details appear on main shipment endpoint
    shp_detail = client.get(f"/shipments/{shipment_id}")
    assert shp_detail.status_code == 200
    assert shp_detail.json()["customs"]["document_number"] == "BOE-2024-887412"
    assert shp_detail.json()["customs"]["status"] == "Duty Paid"


def test_containers_and_detention(client, seed_data):
    """Tests container registration and automatic free time calculation."""
    shipment_id = _create_test_shipment(client, seed_data, "TEST-CONT-001")

    discharge = datetime.utcnow()
    last_free = discharge + timedelta(days=14)

    container_payload = {
        "container_number": "MSKU1098273",
        "seal_number": "SL-99881",
        "container_type": "40HC",
        "free_days": 14,
        "discharge_date": discharge.isoformat(),
        "last_free_date": last_free.isoformat(),
        "status": "Discharged at Port",
        "daily_detention_rate": 180.0,
        "return_depot": "APM Terminals JNPT",
    }
    res = client.post(f"/shipments/{shipment_id}/containers", json=container_payload)
    assert res.status_code == 201
    assert res.json()["container_number"] == "MSKU1098273"
    assert res.json()["free_days"] == 14

    # List containers
    list_res = client.get(f"/shipments/{shipment_id}/containers")
    assert list_res.status_code == 200
    assert len(list_res.json()) == 1


def test_separate_container_clocks_and_penalty_exposure(client, seed_data):
    shipment_id = _create_test_shipment(client, seed_data, "TEST-CLOCKS-001")
    now = datetime.utcnow()
    payload = {
        "container_number": "CLOCK-001",
        "discharge_date": now.isoformat(),
        "free_days": 7,
        "daily_demurrage_rate": 100.0,
        "demurrage_free_until": (now - timedelta(hours=26)).isoformat(),
        "gated_out_date": None,
        "detention_free_days": 5,
        "detention_free_until": (now - timedelta(hours=50)).isoformat(),
        "daily_detention_rate": 40.0,
        "empty_return_date": None,
    }

    created = client.post(
        f"/shipments/{shipment_id}/containers", json=payload
    )
    assert created.status_code == 201
    container = created.json()
    assert container["demurrage_penalty_exposure"] == 200.0
    assert container["detention_penalty_exposure"] == 120.0
    assert container["demurrage_escalation"] == "CRITICAL"
    assert container["detention_escalation"] == "CRITICAL"

    queued = client.get("/work-queue")
    assert queued.status_code == 200
    container_tasks = [
        task for task in queued.json()["tasks"]
        if task.get("container_id") == container["id"]
    ]
    assert {task["task_type"] for task in container_tasks} == {
        "demurrage_expiring",
        "detention_expiring",
    }
    assert all(task["escalation_level"] == "CRITICAL" for task in container_tasks)

    completed = client.patch(
        f"/shipments/{shipment_id}/containers/{container['id']}",
        json={
            "gated_out_date": now.isoformat(),
            "empty_return_date": now.isoformat(),
        },
    )
    assert completed.status_code == 200
    assert completed.json()["demurrage_penalty_exposure"] == 200.0
    assert completed.json()["detention_penalty_exposure"] == 120.0
    assert completed.json()["escalation_level"] is None


def test_container_clock_warning_and_automatic_deadlines(client, seed_data):
    shipment_id = _create_test_shipment(client, seed_data, "TEST-CLOCKS-002")
    now = datetime.utcnow()
    discharge = now
    demurrage_container = client.post(
        f"/shipments/{shipment_id}/containers",
        json={
            "container_number": "CLOCK-002A",
            "discharge_date": discharge.isoformat(),
            "free_days": 7,
            "daily_demurrage_rate": 25,
        },
    )
    assert demurrage_container.status_code == 201
    demurrage = demurrage_container.json()
    demurrage_until = datetime.fromisoformat(demurrage["demurrage_free_until"])
    assert demurrage_until == discharge + timedelta(days=7)

    update = client.patch(
        f"/shipments/{shipment_id}/containers/{demurrage['id']}",
        json={
            "demurrage_free_until": (now + timedelta(hours=36)).isoformat(),
        },
    )
    assert update.status_code == 200
    assert update.json()["demurrage_escalation"] == "WARNING"
    queue = client.get("/work-queue")
    assert queue.status_code == 200
    warning_task = next(
        task for task in queue.json()["tasks"]
        if task.get("container_id") == demurrage["id"]
    )
    assert warning_task["escalation_level"] == "WARNING"

    detention_container = client.post(
        f"/shipments/{shipment_id}/containers",
        json={
            "container_number": "CLOCK-002B",
            "gated_out_date": now.isoformat(),
            "detention_free_days": 3,
            "detention_free_until": (now + timedelta(hours=12)).isoformat(),
        },
    )
    assert detention_container.status_code == 201
    detention = detention_container.json()
    assert detention["detention_escalation"] == "CRITICAL"
    assert datetime.fromisoformat(detention["detention_free_until"]) == (
        now + timedelta(hours=12)
    )


def test_financial_costing_and_invoicing(client, seed_data):
    """Tests buy vs sell charge item costing and gross profit calculation."""
    shipment_id = _create_test_shipment(client, seed_data, "TEST-FIN-001")

    # Add Ocean Freight charge: Buy $2000, Sell $2600
    c1 = {
        "category": "Ocean Freight",
        "description": "Base Ocean Freight FCL",
        "currency": "USD",
        "buy_amount": 2000.0,
        "sell_amount": 2600.0,
        "is_disbursement": False,
    }
    client.post(f"/shipments/{shipment_id}/charges", json=c1)

    # Add Customs Clearance charge: Buy $150, Sell $300
    c2 = {
        "category": "Customs Clearance",
        "description": "CHA Professional Fee",
        "currency": "USD",
        "buy_amount": 150.0,
        "sell_amount": 300.0,
        "is_disbursement": False,
    }
    client.post(f"/shipments/{shipment_id}/charges", json=c2)

    # Add Port Dues Disbursement: Buy $500, Sell $500 (0 margin)
    c3 = {
        "category": "Port Charges",
        "description": "Port Dues & CFS",
        "currency": "USD",
        "buy_amount": 500.0,
        "sell_amount": 500.0,
        "is_disbursement": True,
    }
    client.post(f"/shipments/{shipment_id}/charges", json=c3)

    # Get Financial Summary
    fin_res = client.get(f"/shipments/{shipment_id}/financial-summary")
    assert fin_res.status_code == 200
    summary = fin_res.json()
    # Total Revenue: 2600 + 300 + 500 = 3400
    # Total Cost: 2000 + 150 + 500 = 2650
    # Gross Profit: 3400 - 2650 = 750
    assert summary["total_revenue"] == 3400.0
    assert summary["total_cost"] == 2650.0
    assert summary["gross_profit"] == 750.0
    assert summary["margin_percentage"] == round(750.0 / 3400.0 * 100.0, 1)

    # Generate Invoice
    inv_payload = {
        "invoice_number": "INV-2024-TEST-99",
        "currency": "USD",
        "notes": "Payment due within 15 days",
    }
    inv_res = client.post(f"/shipments/{shipment_id}/invoices", json=inv_payload)
    assert inv_res.status_code == 201
    assert inv_res.json()["invoice_number"] == "INV-2024-TEST-99"
    assert inv_res.json()["total_amount"] == 3400.0
    inv_id = inv_res.json()["id"]

    # Mark invoice as paid
    pay_res = client.patch(f"/shipments/{shipment_id}/invoices/{inv_id}/pay")
    assert pay_res.status_code == 200
    assert pay_res.json()["status"] == "Paid"


def test_disbursements_are_at_cost_and_agency_services_calculate_tax(client, seed_data):
    shipment_id = _create_test_shipment(client, seed_data, "TEST-TAX-001")

    disbursement = client.post(
        f"/shipments/{shipment_id}/charges",
        json={
            "category": "Customs Duty Advance",
            "description": "Customs duty paid on customer's behalf",
            "cost_amount": 500,
            "is_disbursement": True,
        },
    )
    assert disbursement.status_code == 201
    assert disbursement.json()["cost_amount"] == 500
    assert disbursement.json()["buy_amount"] == 500
    assert disbursement.json()["sell_amount"] == 500
    assert disbursement.json()["taxable"] is False
    assert disbursement.json()["tax_amount"] == 0

    agency_service = client.post(
        f"/shipments/{shipment_id}/charges",
        json={
            "category": "Customs Clearance",
            "description": "Agency clearance service",
            "buy_amount": 100,
            "sell_amount": 125,
            "tax_rate_percent": 18,
        },
    )
    assert agency_service.status_code == 201
    assert agency_service.json()["cost_amount"] == 100
    assert agency_service.json()["taxable"] is True
    assert agency_service.json()["tax_amount"] == 22.5

    mismatched_disbursement = client.post(
        f"/shipments/{shipment_id}/charges",
        json={
            "category": "Port Dues",
            "description": "Incorrect markup on pass-through",
            "cost_amount": 100,
            "sell_amount": 110,
            "is_disbursement": True,
        },
    )
    assert mismatched_disbursement.status_code == 422

    summary = client.get(f"/shipments/{shipment_id}/financial-summary")
    assert summary.status_code == 200
    assert summary.json()["total_cost"] == 600
    assert summary.json()["total_revenue"] == 625
    assert summary.json()["gross_profit"] == 25
    assert summary.json()["tax_collected"] == 22.5

    invoice = client.post(
        f"/shipments/{shipment_id}/invoices",
        json={"invoice_number": "TEST-TAX-INV-001"},
    )
    assert invoice.status_code == 201
    assert invoice.json()["total_amount"] == 647.5

