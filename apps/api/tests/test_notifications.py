import json
from datetime import datetime, timedelta
from types import SimpleNamespace
from urllib.parse import parse_qs

from app.models.message_queue import MessageQueue
from app.models.shipment import Shipment


def _create_shipment(client, seed_data, reference_no, status="Draft"):
    job = client.post(
        "/jobs",
        json={
            "organization_id": seed_data["org_a"].id,
            "customer_id": seed_data["cust_a"].id,
            "origin": "Mundra",
            "destination": "Rotterdam",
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
            "status": status,
            "mode": "Ocean FCL",
            "origin": "Mundra",
            "destination": "Rotterdam",
        },
    )
    assert response.status_code == 200
    return response.json()["shipment"]["id"]


def test_exception_hold_queues_customer_alerts_and_restores_prior_state(
    client,
    seed_data,
    db_session,
    monkeypatch,
):
    monkeypatch.setenv("SHIPMENT_ALERT_CHANNELS", "email,whatsapp")
    seed_data["cust_a"].phone = "+15551234567"
    db_session.flush()
    shipment_id = _create_shipment(
        client,
        seed_data,
        "ALERT-HOLD-001",
        status="Customs Filing Pending",
    )

    held = client.patch(
        f"/shipments/{shipment_id}/status",
        json={
            "status": "EXCEPTION_HOLD",
            "note": "<customs hold>",
            "location": "JNPT",
        },
    )
    assert held.status_code == 200
    assert held.json()["status"] == "EXCEPTION_HOLD"
    assert set(held.json()["allowed_transitions"]) == {
        "Customs Filing Pending",
        "Cleared",
    }

    messages = (
        db_session.query(MessageQueue)
        .filter(MessageQueue.shipment_id == shipment_id)
        .order_by(MessageQueue.channel)
        .all()
    )
    assert [message.channel for message in messages] == ["email", "whatsapp"]
    email_message = messages[0]
    assert email_message.status == "queued"
    assert email_message.recipient == seed_data["cust_a"].email
    assert "Exception hold" in email_message.subject
    assert "&lt;customs hold&gt;" not in email_message.body_html
    assert "JNPT" in email_message.body_text
    assert messages[1].recipient == "+15551234567"
    assert "EXCEPTION_HOLD" in messages[1].body_text

    resumed = client.patch(
        f"/shipments/{shipment_id}/status",
        json={"status": "Customs Filing Pending"},
    )
    assert resumed.status_code == 200
    assert resumed.json()["status"] == "Customs Filing Pending"
    assert db_session.get(Shipment, shipment_id).exception_previous_status is None
    assert (
        db_session.query(MessageQueue)
        .filter(MessageQueue.shipment_id == shipment_id)
        .count()
        == 4
    )


def test_message_worker_sends_email_and_retries_provider_errors(
    client,
    seed_data,
    db_session,
    monkeypatch,
):
    monkeypatch.setenv("SHIPMENT_ALERT_CHANNELS", "email")
    monkeypatch.setenv("SMTP_HOST", "smtp.example.test")
    monkeypatch.setenv("SMTP_FROM", "alerts@example.test")
    shipment_id = _create_shipment(
        client,
        seed_data,
        "ALERT-EMAIL-001",
    )
    held = client.patch(
        f"/shipments/{shipment_id}/status",
        json={"status": "EXCEPTION_HOLD"},
    )
    assert held.status_code == 200

    import app.services.notification_manager as notification_manager

    sends = []

    def fail_email(*args):
        sends.append(args)
        raise RuntimeError("temporary SMTP failure")

    monkeypatch.setattr(notification_manager, "_send_email", fail_email)
    now = datetime.utcnow() + timedelta(seconds=1)
    first_run = notification_manager.dispatch_queued_messages(
        db_session,
        now=now,
    )
    assert first_run == {"sent": 0, "retried": 1, "failed": 0}
    message = (
        db_session.query(MessageQueue)
        .filter(MessageQueue.shipment_id == shipment_id)
        .one()
    )
    assert message.status == "queued"
    assert message.attempt_count == 1
    assert message.next_attempt_at > now

    def send_email(*args):
        sends.append(args)

    monkeypatch.setattr(notification_manager, "_send_email", send_email)
    second_run = notification_manager.dispatch_queued_messages(
        db_session,
        now=message.next_attempt_at + timedelta(seconds=1),
    )
    assert second_run == {"sent": 1, "retried": 0, "failed": 0}
    assert sends[0][0] == seed_data["cust_a"].email
    assert sends[1][0] == seed_data["cust_a"].email
    assert message.status == "sent"
    assert message.attempt_count == 2
    assert message.sent_at is not None


def test_twilio_whatsapp_request_uses_configured_sender_and_recipient(
    monkeypatch,
):
    monkeypatch.setenv("TWILIO_ACCOUNT_SID", "ACtest")
    monkeypatch.setenv("TWILIO_AUTH_TOKEN", "test-token")
    monkeypatch.setenv("TWILIO_WHATSAPP_FROM", "whatsapp:+14155238886")
    monkeypatch.setenv("TWILIO_WHATSAPP_CONTENT_SID", "HXtemplate")

    import app.services.notification_manager as notification_manager

    requests = []

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def read(self):
            return json.dumps({"sid": "SM123"}).encode()

    def fake_urlopen(request, timeout):
        requests.append((request, timeout))
        return Response()

    monkeypatch.setattr(notification_manager, "urlopen", fake_urlopen)
    result = notification_manager._send_twilio_message(
        SimpleNamespace(
            channel="whatsapp",
            recipient="+15551234567",
            body_text="Shipment exception alert",
        )
    )

    request, timeout = requests[0]
    form = parse_qs(request.data.decode())
    assert result == "SM123"
    assert form["From"] == ["whatsapp:+14155238886"]
    assert form["To"] == ["whatsapp:+15551234567"]
    assert form["ContentSid"] == ["HXtemplate"]
    assert json.loads(form["ContentVariables"][0]) == {
        "1": "Shipment exception alert"
    }
    assert timeout == 30


def test_tracking_webhook_status_transition_enqueues_one_alert(
    client,
    seed_data,
    db_session,
    monkeypatch,
):
    monkeypatch.setenv("SHIPMENT_ALERT_CHANNELS", "email")
    secret = "test-notification-webhook-secret"
    monkeypatch.setenv("TRACKING_WEBHOOK_SECRET", secret)
    shipment_id = _create_shipment(
        client,
        seed_data,
        "ALERT-WEBHOOK-001",
        status="Gate-in Pending",
    )
    event = {
        "provider": "project44",
        "event_id": "notification-departure-001",
        "shipment_reference": "ALERT-WEBHOOK-001",
        "event_code": "DEPA",
        "event_name": "Vessel Departure",
        "event_time": datetime.utcnow().isoformat(),
    }
    headers = {"X-Tracking-Webhook-Secret": secret}
    endpoint = "/api/v1/integrations/tracking/webhook"

    first = client.post(endpoint, json=event, headers=headers)
    replay = client.post(endpoint, json=event, headers=headers)

    assert first.status_code == 200
    assert first.json()["events"][0]["shipment_status"] == "In Transit"
    assert replay.status_code == 200
    assert replay.json()["events"][0]["duplicate"] is True
    assert (
        db_session.query(MessageQueue)
        .filter(MessageQueue.shipment_id == shipment_id)
        .count()
        == 1
    )
