from datetime import datetime, timedelta, timezone
from decimal import Decimal


def _headers(token):
    return {"Authorization": f"Bearer {token}"}


def _rate_card(
    client,
    token,
    carrier,
    *,
    freight="1000.00",
    origin_thc="200.00",
    destination_thc="300.00",
    cha_fee="50.00",
    transport="150.00",
    margin="20.00",
    currency="USD",
    valid_from=None,
    valid_until=None,
):
    payload = {
        "origin": "Mundra",
        "destination": "Rotterdam",
        "transport_mode": "Ocean FCL",
        "carrier": carrier,
        "currency": currency,
        "freight_cost": freight,
        "origin_thc_cost": origin_thc,
        "destination_thc_cost": destination_thc,
        "cha_fee_cost": cha_fee,
        "transport_cost": transport,
        "margin_percent": margin,
        "transit_days": 28,
    }
    if valid_from is not None:
        payload["valid_from"] = valid_from.isoformat()
    if valid_until is not None:
        payload["valid_until"] = valid_until.isoformat()
    return client.post("/rate-cards", json=payload, headers=_headers(token))


def _create_quote(client, token, customer_id, **overrides):
    payload = {
        "customer_id": customer_id,
        "origin": "Mundra",
        "destination": "Rotterdam",
        "transport_mode": "Ocean FCL",
        "currency": "USD",
    }
    payload.update(overrides)
    return client.post("/quotes", json=payload, headers=_headers(token))


def test_quote_selects_lowest_matching_rate_and_snapshots_margin(
    client,
    seed_data,
):
    today = datetime.now(timezone.utc).date()
    expired = _rate_card(
        client,
        seed_data["token_a"],
        "Expired Line",
        freight="10.00",
        origin_thc="0.00",
        destination_thc="0.00",
        cha_fee="0.00",
        transport="0.00",
        valid_from=today - timedelta(days=30),
        valid_until=today - timedelta(days=1),
    )
    expensive = _rate_card(client, seed_data["token_a"], "Ocean Line A")
    cheapest = _rate_card(
        client,
        seed_data["token_a"],
        "Ocean Line B",
        freight="800.00",
        origin_thc="120.00",
        destination_thc="240.00",
        cha_fee="40.00",
        transport="100.00",
    )
    other_currency = _rate_card(
        client,
        seed_data["token_a"],
        "Euro Line",
        freight="1.00",
        origin_thc="0.00",
        destination_thc="0.00",
        cha_fee="0.00",
        transport="0.00",
        currency="EUR",
    )
    for response in (expired, expensive, cheapest, other_currency):
        assert response.status_code == 201, response.json()

    response = _create_quote(
        client,
        seed_data["token_a"],
        seed_data["cust_a"].id,
    )
    assert response.status_code == 201
    quote = response.json()
    assert quote["carrier"] == "Ocean Line B"
    assert quote["total_cost"] == "1300.00"
    assert quote["margin_percent"] == "20.00"
    assert quote["total_sell"] == "1560.00"
    assert quote["status"] == "Issued"
    assert quote["valid_until"] == (today + timedelta(days=14)).isoformat()
    assert sum(
        Decimal(item["sell_amount"]) for item in quote["line_items"]
    ) == Decimal(quote["total_sell"])

    updated_rate = client.patch(
        f"/rate-cards/{cheapest.json()['id']}",
        json={"freight_cost": "5000.00"},
        headers=_headers(seed_data["token_a"]),
    )
    assert updated_rate.status_code == 200
    persisted_quote = client.get(
        f"/quotes/{quote['id']}",
        headers=_headers(seed_data["token_a"]),
    )
    assert persisted_quote.status_code == 200
    assert persisted_quote.json()["total_sell"] == "1560.00"


def test_quote_margin_override_zero_and_pdf_export(
    client,
    seed_data,
):
    card = _rate_card(client, seed_data["token_a"], "PDF Line")
    assert card.status_code == 201
    quote_response = _create_quote(
        client,
        seed_data["token_a"],
        seed_data["cust_a"].id,
        margin_percent="0.00",
        valid_for_days=7,
    )
    assert quote_response.status_code == 201
    quote = quote_response.json()
    assert quote["margin_percent"] == "0.00"
    assert quote["total_sell"] == quote["total_cost"] == "1700.00"

    pdf = client.get(
        f"/quotes/{quote['id']}/pdf",
        headers=_headers(seed_data["token_a"]),
    )
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.headers["content-disposition"].endswith(
        f'filename="{quote["quote_number"]}.pdf"'
    )
    assert pdf.content.startswith(b"%PDF-")
    assert len(pdf.content) > 1500


def test_rate_cards_and_quotes_are_tenant_scoped_and_validate_inputs(
    client,
    seed_data,
):
    rate = _rate_card(client, seed_data["token_a"], "Private Line")
    assert rate.status_code == 201
    rate_id = rate.json()["id"]
    quote = _create_quote(
        client,
        seed_data["token_a"],
        seed_data["cust_a"].id,
    )
    assert quote.status_code == 201

    other_tenant_rates = client.get(
        "/rate-cards",
        headers=_headers(seed_data["token_b"]),
    )
    assert other_tenant_rates.status_code == 200
    assert other_tenant_rates.json() == []
    other_tenant_quote = client.get(
        f"/quotes/{quote.json()['id']}",
        headers=_headers(seed_data["token_b"]),
    )
    assert other_tenant_quote.status_code == 404

    foreign_rate_update = client.patch(
        f"/rate-cards/{rate_id}",
        json={"is_active": False},
        headers=_headers(seed_data["token_b"]),
    )
    assert foreign_rate_update.status_code == 404
    deactivated = client.patch(
        f"/rate-cards/{rate_id}",
        json={"is_active": False},
        headers=_headers(seed_data["token_a"]),
    )
    assert deactivated.status_code == 200
    assert deactivated.json()["is_active"] is False
    assert client.get(
        "/rate-cards",
        headers=_headers(seed_data["token_a"]),
    ).json() == []
    assert client.get(
        "/rate-cards",
        params={"active_only": False},
        headers=_headers(seed_data["token_a"]),
    ).json()[0]["id"] == rate_id

    invalid_rate = client.post(
        "/rate-cards",
        json={
            "origin": "Mundra",
            "destination": "Rotterdam",
            "transport_mode": "Ocean FCL",
            "carrier": "Invalid Line",
            "freight_cost": "0.00",
        },
        headers=_headers(seed_data["token_a"]),
    )
    assert invalid_rate.status_code == 422

    absent_lane = _create_quote(
        client,
        seed_data["token_a"],
        seed_data["cust_a"].id,
        origin="Chennai",
    )
    assert absent_lane.status_code == 404

    foreign_customer = _create_quote(
        client,
        seed_data["token_a"],
        seed_data["cust_b"].id,
    )
    assert foreign_customer.status_code == 404
