def test_customer_tenant_isolation_on_job_creation(client, seed_data):
    """Verifies that an organization cannot create a Job using another organization's Customer."""
    # Attempt to create Job for Org A with Customer from Org B
    payload = {
        "organization_id": seed_data["org_a"].id,
        "customer_id": seed_data["cust_b"].id,  # belongs to Org B
        "origin": "Shanghai Port",
        "destination": "Nhava Sheva (INNSA1)",
        "transport_mode": "Ocean FCL",
        "cargo_profile": "Standard",
        "status": "New",
    }
    response = client.post("/jobs", json=payload)
    assert response.status_code == 400
    assert "Customer does not belong to specified organization" in response.json()["detail"]


def test_shipment_assignment_tenant_isolation(client, seed_data):
    """Verifies that an operator from Org B cannot be assigned to a shipment of Org A."""
    # 1. Create a legitimate Job for Org A
    job_payload = {
        "organization_id": seed_data["org_a"].id,
        "customer_id": seed_data["cust_a"].id,
        "origin": "Hamburg, Germany",
        "destination": "Jebel Ali, UAE",
        "transport_mode": "Ocean FCL",
        "cargo_profile": "Standard",
    }
    job_res = client.post("/jobs", json=job_payload)
    assert job_res.status_code == 200
    job_id = job_res.json()["id"]

    # 2. Create Shipment for Org A
    shipment_payload = {
        "job_id": job_id,
        "reference_no": "TEST-TENANT-SHP-001",
        "status": "Booking Confirmed",
        "mode": "Ocean FCL",
        "origin": "Hamburg, Germany",
        "destination": "Jebel Ali, UAE",
    }
    shp_res = client.post("/shipments", json=shipment_payload)
    assert shp_res.status_code == 200
    shipment_id = shp_res.json()["shipment"]["id"]

    # 3. Attempt to assign Charlie (Admin from Org B) to Org A's shipment
    assign_payload = {
        "employee_id": seed_data["admin_b"].id,  # Org B
        "assigned_by": seed_data["admin_a"].id,  # Org A
    }
    assign_res = client.post(f"/shipments/{shipment_id}/assign", json=assign_payload)
    assert assign_res.status_code == 403
    assert "Employee does not belong to shipment organization" in assign_res.json()["detail"]


def test_employee_management_tenant_isolation(client, seed_data):
    """Verifies that Org A manager only sees Org A employees, not Org B."""
    headers_a = {"Authorization": f"Bearer {seed_data['token_a']}"}
    res_a = client.get("/employees", headers=headers_a)
    assert res_a.status_code == 200
    employees_a = res_a.json()

    # Should see Alice Admin and Bob Ops
    emails_a = [e["email"] for e in employees_a]
    assert "alice@oryzen.com" in emails_a
    assert "bob@oryzen.com" in emails_a
    assert "charlie@competitor.com" not in emails_a

    # Org B token should only see Charlie Competitor
    headers_b = {"Authorization": f"Bearer {seed_data['token_b']}"}
    res_b = client.get("/employees", headers=headers_b)
    assert res_b.status_code == 200
    employees_b = res_b.json()
    emails_b = [e["email"] for e in employees_b]
    assert "charlie@competitor.com" in emails_b
    assert "alice@oryzen.com" not in emails_b

