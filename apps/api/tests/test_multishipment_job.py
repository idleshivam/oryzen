def test_multiple_shipments_per_job(client, seed_data):
    """Verifies that a single commercial Job can have multiple operational shipments (multi-leg/split)."""
    # 1. Create a commercial Job
    job_payload = {
        "organization_id": seed_data["org_a"].id,
        "customer_id": seed_data["cust_a"].id,
        "origin": "Rotterdam, Netherlands",
        "destination": "Nhava Sheva, India",
        "transport_mode": "Ocean FCL",
        "cargo_profile": "Standard",
        "status": "In Progress",
    }
    job_res = client.post("/jobs", json=job_payload)
    assert job_res.status_code == 200
    job_id = job_res.json()["id"]

    # 2. Create Shipment Leg 1
    leg1_payload = {
        "job_id": job_id,
        "reference_no": "ORZ-SPLIT-001-A",
        "status": "In Transit",
        "mode": "Ocean FCL",
        "origin": "Rotterdam, Netherlands",
        "destination": "Jebel Ali, UAE",
        "carrier": "Maersk Line",
        "vessel": "Maersk Mc-Kinney Moller",
        "container_count": 2,
    }
    shp1_res = client.post("/shipments", json=leg1_payload)
    assert shp1_res.status_code == 200
    assert shp1_res.json()["shipment"]["reference_no"] == "ORZ-SPLIT-001-A"

    # 3. Create Shipment Leg 2 under the SAME Job (this previously failed due to unique constraint)
    leg2_payload = {
        "job_id": job_id,
        "reference_no": "ORZ-SPLIT-001-B",
        "status": "Booking Confirmed",
        "mode": "Ocean FCL",
        "origin": "Jebel Ali, UAE",
        "destination": "Nhava Sheva, India",
        "carrier": "Hapag-Lloyd",
        "vessel": "Al Jmeliyah",
        "container_count": 2,
    }
    shp2_res = client.post("/shipments", json=leg2_payload)
    assert shp2_res.status_code == 200
    assert shp2_res.json()["shipment"]["reference_no"] == "ORZ-SPLIT-001-B"

    # 4. Attempt to create duplicate reference number
    dup_res = client.post("/shipments", json=leg2_payload)
    assert dup_res.status_code == 400
    assert "already exists" in dup_res.json()["detail"]

    # 5. Fetch Job and verify both shipments are returned
    job_detail_res = client.get(f"/jobs/{job_id}")
    assert job_detail_res.status_code == 200
    job_data = job_detail_res.json()
    assert len(job_data["shipments"]) == 2
    refs = [s["reference_no"] for s in job_data["shipments"]]
    assert "ORZ-SPLIT-001-A" in refs
    assert "ORZ-SPLIT-001-B" in refs

