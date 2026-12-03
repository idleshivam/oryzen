def test_register_organization_and_login(client):
    """Tests self-service organization signup and subsequent login."""
    # 1. Register organization
    reg_payload = {
        "organization_name": "Apex Global Freight",
        "organization_code": "APEX-GF",
        "admin_name": "Samantha Apex",
        "admin_email": "samantha@apex.com",
        "password": "apex_secret_password",
        "department": "Management",
    }
    reg_res = client.post("/auth/register", json=reg_payload)
    assert reg_res.status_code == 200
    token_data = reg_res.json()
    assert "access_token" in token_data
    assert token_data["employee"]["email"] == "samantha@apex.com"

    # 2. Login with correct password
    login_payload = {
        "email": "samantha@apex.com",
        "password": "apex_secret_password",
    }
    login_res = client.post("/auth/login", json=login_payload)
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]

    # 3. Access /auth/me with Bearer token
    me_res = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_res.status_code == 200
    assert me_res.json()["name"] == "Samantha Apex"
    assert me_res.json()["role_name"] == "Admin"


def test_login_invalid_password(client, seed_data):
    """Tests that incorrect passwords fail with 401."""
    login_payload = {
        "email": "alice@oryzen.com",
        "password": "wrong_password_here",
    }
    login_res = client.post("/auth/login", json=login_payload)
    assert login_res.status_code == 401
    assert "Invalid email or password" in login_res.json()["detail"]


def test_manager_invite_and_deactivate_employee(client, seed_data):
    """Tests that a manager can invite a new employee and toggle activation status."""
    headers = {"Authorization": f"Bearer {seed_data['token_a']}"}

    # 1. Invite a documentation specialist
    invite_payload = {
        "name": "Diana Docs",
        "email": "diana@oryzen.com",
        "password": "diana_password_123",
        "role_id": seed_data["role_ops_a"].id,
        "department": "Documentation",
    }
    res = client.post("/employees", json=invite_payload, headers=headers)
    assert res.status_code == 201
    emp_id = res.json()["id"]
    assert res.json()["status"] == "Active"

    # 2. Diana can log in
    diana_login = client.post(
        "/auth/login",
        json={"email": "diana@oryzen.com", "password": "diana_password_123"},
    )
    assert diana_login.status_code == 200

    # 3. Manager deactivates Diana
    patch_res = client.patch(
        f"/employees/{emp_id}",
        json={"status": "Inactive"},
        headers=headers,
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["status"] == "Inactive"

    # 4. Deactivated Diana cannot log in
    diana_login_after = client.post(
        "/auth/login",
        json={"email": "diana@oryzen.com", "password": "diana_password_123"},
    )
    assert diana_login_after.status_code == 403
    assert "deactivated" in diana_login_after.json()["detail"]

