import asyncio
import io
import json
import smtplib
from datetime import datetime, timedelta
from types import SimpleNamespace
from urllib.parse import parse_qs
from urllib.error import HTTPError

import pytest
from app.core.security import create_access_token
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
        raise smtplib.SMTPServerDisconnected("temporary SMTP failure")

    monkeypatch.setattr(notification_manager, "_send_email", fail_email)
    now = datetime.utcnow() + timedelta(seconds=1)
    first_run = notification_manager.dispatch_queued_messages(
        db_session,
        now=now,
    )
    assert first_run == {
        "sent": 0,
        "retried": 1,
        "failed": 0,
        "suppressed": 0,
        "deferred": 0,
    }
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
    assert second_run == {
        "sent": 1,
        "retried": 0,
        "failed": 0,
        "suppressed": 0,
        "deferred": 0,
    }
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


def test_customer_notification_preferences_are_tenant_scoped_and_audited(
    client,
    seed_data,
    db_session,
):
    seed_data["cust_a"].phone = "+15551234567"
    db_session.flush()
    unauthenticated = client.get(
        f"/customers/{seed_data['cust_a'].id}/notification-preferences",
    )
    assert unauthenticated.status_code == 401

    ops_token = create_access_token(
        data={
            "sub": str(seed_data["ops_a"].id),
            "org": seed_data["org_a"].id,
        }
    )
    unauthorized = client.patch(
        f"/customers/{seed_data['cust_a'].id}/notification-preferences/sms",
        json={"enabled": True},
        headers={"Authorization": f"Bearer {ops_token}"},
    )
    assert unauthorized.status_code == 403

    headers = {"Authorization": f"Bearer {seed_data['token_a']}"}
    response = client.get(
        f"/customers/{seed_data['cust_a'].id}/notification-preferences",
        headers=headers,
    )
    assert response.status_code == 200
    initial = {item["channel"]: item for item in response.json()}
    assert initial["email"]["enabled"] is True
    assert initial["sms"]["enabled"] is False
    assert initial["sms"]["consent_status"] == "not_provided"

    updated = client.patch(
        f"/customers/{seed_data['cust_a'].id}/notification-preferences/sms",
        json={"enabled": True},
        headers=headers,
    )
    assert updated.status_code == 200
    assert updated.json()["enabled"] is True
    assert updated.json()["consent_status"] == "not_provided"

    consent = client.post(
        f"/customers/{seed_data['cust_a'].id}/notification-preferences/sms/consent",
        json={"consent_source": "signed service agreement"},
        headers=headers,
    )
    assert consent.status_code == 200
    assert consent.json()["consent_status"] == "active"
    assert consent.json()["consented_at"] is not None
    assert consent.json()["consent_recipient"] == "+15551234567"
    assert consent.json()["consent_source"] == "signed service agreement"

    revoked = client.post(
        f"/customers/{seed_data['cust_a'].id}/notification-preferences/sms/revoke",
        headers=headers,
    )
    assert revoked.status_code == 200
    assert revoked.json()["enabled"] is False
    assert revoked.json()["consent_status"] == "revoked"
    assert revoked.json()["revoked_at"] is not None

    cross_tenant_headers = {"Authorization": f"Bearer {seed_data['token_b']}"}
    cross_tenant = client.get(
        f"/customers/{seed_data['cust_a'].id}/notification-preferences",
        headers=cross_tenant_headers,
    )
    assert cross_tenant.status_code == 404


@pytest.mark.parametrize("channel", ["sms", "whatsapp"])
def test_mobile_notification_without_consent_is_suppressed_without_provider_call(
    channel,
    client,
    seed_data,
    db_session,
    monkeypatch,
):
    monkeypatch.setenv("SHIPMENT_ALERT_CHANNELS", channel)
    seed_data["cust_a"].phone = "+15551234567"
    db_session.flush()
    shipment_id = _create_shipment(
        client,
        seed_data,
        f"ALERT-{channel.upper()}-NO-CONSENT",
    )
    transitioned = client.patch(
        f"/shipments/{shipment_id}/status",
        json={"status": "EXCEPTION_HOLD"},
    )
    assert transitioned.status_code == 200

    import app.services.notification_manager as notification_manager

    sends = []
    monkeypatch.setattr(
        notification_manager,
        "_deliver_message",
        lambda message: sends.append(message.id),
    )
    result = notification_manager.dispatch_queued_messages(
        db_session,
        now=datetime.utcnow() + timedelta(seconds=1),
    )
    message = (
        db_session.query(MessageQueue)
        .filter(MessageQueue.shipment_id == shipment_id)
        .one()
    )

    assert result["suppressed"] == 1
    assert message.status == "suppressed"
    assert message.attempt_count == 0
    assert f"no active {channel.upper()} consent" in message.last_error
    assert "+15551234567" not in message.last_error
    assert sends == []


def test_missing_provider_defers_eligible_message_without_consuming_attempt(
    client,
    seed_data,
    db_session,
    monkeypatch,
):
    monkeypatch.setenv("SHIPMENT_ALERT_CHANNELS", "email")
    monkeypatch.setenv("SMTP_HOST", "")
    monkeypatch.setenv("SMTP_FROM", "")
    shipment_id = _create_shipment(client, seed_data, "ALERT-NO-PROVIDER-001")
    held = client.patch(
        f"/shipments/{shipment_id}/status",
        json={"status": "EXCEPTION_HOLD"},
    )
    assert held.status_code == 200

    import app.services.notification_manager as notification_manager

    now = datetime.utcnow() + timedelta(seconds=1)
    result = notification_manager.dispatch_queued_messages(db_session, now=now)
    message = (
        db_session.query(MessageQueue)
        .filter(MessageQueue.shipment_id == shipment_id)
        .one()
    )

    assert result["deferred"] == 1
    assert message.status == "queued"
    assert message.attempt_count == 0
    assert message.next_attempt_at > now


def test_sms_consent_is_checked_again_at_dispatch_time(
    client,
    seed_data,
    db_session,
    monkeypatch,
):
    monkeypatch.setenv("SHIPMENT_ALERT_CHANNELS", "sms")
    monkeypatch.setenv("TWILIO_ACCOUNT_SID", "ACtest")
    monkeypatch.setenv("TWILIO_AUTH_TOKEN", "test-token")
    monkeypatch.setenv("TWILIO_FROM_NUMBER", "+14155550100")
    seed_data["cust_a"].phone = "+15551234567"
    db_session.flush()
    shipment_id = _create_shipment(client, seed_data, "ALERT-SMS-CONSENT")
    held = client.patch(
        f"/shipments/{shipment_id}/status",
        json={"status": "EXCEPTION_HOLD"},
    )
    assert held.status_code == 200

    headers = {"Authorization": f"Bearer {seed_data['token_a']}"}
    consent = client.post(
        f"/customers/{seed_data['cust_a'].id}/notification-preferences/sms/consent",
        json={"consent_source": "signed service agreement"},
        headers=headers,
    )
    assert consent.status_code == 200

    import app.services.notification_manager as notification_manager

    sends = []
    monkeypatch.setattr(
        notification_manager,
        "_deliver_message",
        lambda message: sends.append(message.id) or "SM123",
    )
    result = notification_manager.dispatch_queued_messages(
        db_session,
        now=datetime.utcnow() + timedelta(seconds=1),
    )
    message = (
        db_session.query(MessageQueue)
        .filter(MessageQueue.shipment_id == shipment_id)
        .one()
    )
    assert result["sent"] == 1
    assert message.status == "sent"
    assert message.provider_message_id == "SM123"
    assert sends == [message.id]


def test_sms_consent_does_not_follow_a_changed_customer_number(
    client,
    seed_data,
    db_session,
    monkeypatch,
):
    monkeypatch.setenv("SHIPMENT_ALERT_CHANNELS", "sms")
    seed_data["cust_a"].phone = "+15551234567"
    db_session.flush()
    headers = {"Authorization": f"Bearer {seed_data['token_a']}"}
    consent = client.post(
        f"/customers/{seed_data['cust_a'].id}/notification-preferences/sms/consent",
        json={"consent_source": "signed service agreement"},
        headers=headers,
    )
    assert consent.status_code == 200

    seed_data["cust_a"].phone = "+15557654321"
    db_session.flush()
    shipment_id = _create_shipment(client, seed_data, "ALERT-SMS-NUMBER-CHANGE")
    held = client.patch(
        f"/shipments/{shipment_id}/status",
        json={"status": "EXCEPTION_HOLD"},
    )
    assert held.status_code == 200

    import app.services.notification_manager as notification_manager

    monkeypatch.setattr(
        notification_manager,
        "_deliver_message",
        lambda _message: pytest.fail("notification used consent for an old number"),
    )
    result = notification_manager.dispatch_queued_messages(
        db_session,
        now=datetime.utcnow() + timedelta(seconds=1),
    )
    message = (
        db_session.query(MessageQueue)
        .filter(MessageQueue.shipment_id == shipment_id)
        .one()
    )
    assert result["suppressed"] == 1
    assert message.status == "suppressed"
    assert "no active SMS consent" in message.last_error


@pytest.mark.parametrize("change", ["revoke", "disable"])
def test_sms_revocation_or_disabled_preference_suppresses_queued_delivery(
    change,
    client,
    seed_data,
    db_session,
    monkeypatch,
):
    monkeypatch.setenv("SHIPMENT_ALERT_CHANNELS", "sms")
    seed_data["cust_a"].phone = "+15551234567"
    db_session.flush()
    headers = {"Authorization": f"Bearer {seed_data['token_a']}"}
    consent = client.post(
        f"/customers/{seed_data['cust_a'].id}/notification-preferences/sms/consent",
        json={"consent_source": "signed service agreement"},
        headers=headers,
    )
    assert consent.status_code == 200

    shipment_id = _create_shipment(client, seed_data, f"ALERT-SMS-{change}")
    held = client.patch(
        f"/shipments/{shipment_id}/status",
        json={"status": "EXCEPTION_HOLD"},
    )
    assert held.status_code == 200
    if change == "revoke":
        response = client.post(
            f"/customers/{seed_data['cust_a'].id}/notification-preferences/sms/revoke",
            headers=headers,
        )
    else:
        response = client.patch(
            f"/customers/{seed_data['cust_a'].id}/notification-preferences/sms",
            json={"enabled": False},
            headers=headers,
        )
    assert response.status_code == 200

    import app.services.notification_manager as notification_manager

    monkeypatch.setattr(
        notification_manager,
        "_deliver_message",
        lambda _message: pytest.fail("suppressed notification reached provider"),
    )
    result = notification_manager.dispatch_queued_messages(
        db_session,
        now=datetime.utcnow() + timedelta(seconds=1),
    )
    message = (
        db_session.query(MessageQueue)
        .filter(MessageQueue.shipment_id == shipment_id)
        .one()
    )
    assert result["suppressed"] == 1
    assert message.status == "suppressed"
    if change == "revoke":
        assert "no active SMS consent" in message.last_error
    else:
        assert "disabled" in message.last_error


def test_employee_notification_is_not_gated_by_customer_consent(
    client,
    seed_data,
    db_session,
    monkeypatch,
):
    monkeypatch.setenv("SHIPMENT_ALERT_CHANNELS", "email")
    monkeypatch.setenv("SMTP_HOST", "smtp.example.test")
    monkeypatch.setenv("SMTP_FROM", "alerts@example.test")
    shipment_id = _create_shipment(client, seed_data, "ALERT-EMPLOYEE-001")
    held = client.patch(
        f"/shipments/{shipment_id}/status",
        json={"status": "EXCEPTION_HOLD"},
    )
    assert held.status_code == 200
    message = (
        db_session.query(MessageQueue)
        .filter(MessageQueue.shipment_id == shipment_id)
        .one()
    )
    message.recipient_type = "employee"
    message.recipient_customer_id = None
    message.recipient_employee_id = seed_data["admin_a"].id
    message.recipient = seed_data["admin_a"].email
    db_session.commit()

    import app.services.notification_manager as notification_manager

    sends = []
    monkeypatch.setattr(
        notification_manager,
        "_deliver_message",
        lambda item: sends.append(item.recipient),
    )
    result = notification_manager.dispatch_queued_messages(
        db_session,
        now=datetime.utcnow() + timedelta(seconds=1),
    )
    assert result["sent"] == 1
    assert message.status == "sent"
    assert sends == [seed_data["admin_a"].email]


def test_unexpected_provider_error_does_not_abort_dispatch_batch(
    client,
    seed_data,
    db_session,
    monkeypatch,
):
    monkeypatch.setenv("SHIPMENT_ALERT_CHANNELS", "email")
    monkeypatch.setenv("SMTP_HOST", "smtp.example.test")
    monkeypatch.setenv("SMTP_FROM", "alerts@example.test")
    shipment_ids = [
        _create_shipment(client, seed_data, "ALERT-UNEXPECTED-001"),
        _create_shipment(client, seed_data, "ALERT-UNEXPECTED-002"),
    ]
    for shipment_id in shipment_ids:
        held = client.patch(
            f"/shipments/{shipment_id}/status",
            json={"status": "EXCEPTION_HOLD"},
        )
        assert held.status_code == 200

    import app.services.notification_manager as notification_manager

    sends = []

    def deliver(message):
        sends.append(message.id)
        if len(sends) == 1:
            raise LookupError("sensitive recipient detail")

    monkeypatch.setattr(notification_manager, "_deliver_message", deliver)
    result = notification_manager.dispatch_queued_messages(
        db_session,
        now=datetime.utcnow() + timedelta(seconds=1),
    )
    messages = (
        db_session.query(MessageQueue)
        .filter(MessageQueue.shipment_id.in_(shipment_ids))
        .order_by(MessageQueue.id)
        .all()
    )

    assert result["retried"] == 1
    assert result["sent"] == 1
    assert messages[0].status == "queued"
    assert messages[0].attempt_count == 1
    assert "sensitive recipient detail" not in messages[0].last_error
    assert messages[1].status == "sent"


def test_scheduler_survives_unexpected_dispatch_exception(monkeypatch):
    import app.services.notification_manager as notification_manager

    calls = []

    async def fake_to_thread(_function):
        calls.append(True)
        if len(calls) == 1:
            raise RuntimeError("sensitive exception detail")

    async def stop_after_second_iteration(_seconds):
        if len(calls) == 2:
            raise asyncio.CancelledError()

    monkeypatch.setattr(notification_manager.asyncio, "to_thread", fake_to_thread)
    monkeypatch.setattr(
        notification_manager.asyncio,
        "sleep",
        stop_after_second_iteration,
    )
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(notification_manager.run_message_queue_scheduler())
    assert len(calls) == 2


def test_twilio_http_error_with_non_object_body_is_handled_safely(monkeypatch):
    monkeypatch.setenv("TWILIO_ACCOUNT_SID", "ACtest")
    monkeypatch.setenv("TWILIO_AUTH_TOKEN", "test-token")
    monkeypatch.setenv("TWILIO_FROM_NUMBER", "+14155550100")

    import app.services.notification_manager as notification_manager

    def reject_request(_request, timeout):
        raise HTTPError(
            "https://api.twilio.test",
            400,
            "bad request",
            {},
            io.BytesIO(b"[]"),
        )

    monkeypatch.setattr(notification_manager, "urlopen", reject_request)
    with pytest.raises(notification_manager.DeliveryFailure) as error:
        notification_manager._send_twilio_message(
            SimpleNamespace(
                channel="sms",
                recipient="+15551234567",
                body_text="Shipment alert",
            )
        )
    assert error.value.retryable is False
    assert "HTTP 400" in str(error.value)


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
