import asyncio
import base64
import html
import json
import logging
import os
import smtplib
from datetime import datetime, timedelta
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models.message_queue import MessageQueue
from app.models.shipment import Shipment
from app.models.timeline import TimelineEvent
from app.services.email_digest import _send_email


logger = logging.getLogger(__name__)
SUPPORTED_CHANNELS = {"email", "sms", "whatsapp"}
QUEUE_BATCH_SIZE = 25
QUEUE_POLL_SECONDS = 5
STALE_CLAIM_TIMEOUT = timedelta(minutes=15)
MAX_RETRY_DELAY = timedelta(hours=1)


def selected_shipment_alert_channels() -> set[str]:
    configured = os.getenv("SHIPMENT_ALERT_CHANNELS", "email")
    return {
        channel.strip().casefold()
        for channel in configured.split(",")
        if channel.strip().casefold() in SUPPORTED_CHANNELS
    }


def _channel_is_deliverable(channel: str) -> bool:
    if channel == "email":
        return bool(os.getenv("SMTP_HOST") and os.getenv("SMTP_FROM"))
    if channel in {"sms", "whatsapp"}:
        sender = (
            os.getenv("TWILIO_WHATSAPP_FROM")
            if channel == "whatsapp"
            else os.getenv("TWILIO_FROM_NUMBER")
        )
        configured = bool(
            os.getenv("TWILIO_ACCOUNT_SID")
            and os.getenv("TWILIO_AUTH_TOKEN")
            and sender
        )
        return configured and (
            channel != "whatsapp"
            or bool(os.getenv("TWILIO_WHATSAPP_CONTENT_SID"))
        )
    return False


def notification_delivery_configured() -> bool:
    return any(
        _channel_is_deliverable(channel)
        for channel in selected_shipment_alert_channels()
    )


def _build_alert_content(
    shipment: Shipment,
    previous_status: str,
    new_status: str,
    location: str | None,
) -> tuple[str, str, str]:
    exception_hold = new_status == "EXCEPTION_HOLD"
    subject = (
        f"Exception hold: shipment {shipment.reference_no}"
        if exception_hold
        else f"Shipment update: {shipment.reference_no} is {new_status}"
    )
    details = [
        f"Shipment: {shipment.reference_no}",
        f"Status: {new_status}",
        f"Previous status: {previous_status}",
        f"Route: {shipment.origin} to {shipment.destination}",
    ]
    if location:
        details.append(f"Location: {location}")
    text = "\n".join(details)

    heading = "Exception hold requires attention" if exception_hold else "Shipment status update"
    html_rows = "".join(
        f"<tr><th align=\"left\">{html.escape(label)}</th>"
        f"<td>{html.escape(value)}</td></tr>"
        for label, value in (
            ("Shipment", shipment.reference_no),
            ("Status", new_status),
            ("Previous status", previous_status),
            ("Route", f"{shipment.origin} to {shipment.destination}"),
        )
    )
    if location:
        html_rows += (
            f"<tr><th align=\"left\">Location</th>"
            f"<td>{html.escape(location)}</td></tr>"
        )
    html_content = (
        "<!doctype html><html><body>"
        f"<h2>{html.escape(heading)}</h2>"
        "<table cellpadding=\"6\" cellspacing=\"0\" border=\"0\">"
        f"{html_rows}</table>"
        "</body></html>"
    )
    return subject, text, html_content


def enqueue_shipment_status_alerts(
    db: Session,
    shipment: Shipment,
    timeline_event: TimelineEvent,
    previous_status: str,
    new_status: str,
    location: str | None = None,
) -> int:
    if previous_status == new_status:
        return 0

    customer = shipment.job.customer
    organization_id = shipment.job.organization_id
    subject, body_text, body_html = _build_alert_content(
        shipment,
        previous_status,
        new_status,
        location,
    )
    recipients = {
        "email": customer.email.strip() if customer.email else None,
        "sms": customer.phone.strip() if customer.phone else None,
        "whatsapp": customer.phone.strip() if customer.phone else None,
    }

    messages = []
    for channel in selected_shipment_alert_channels():
        recipient = recipients[channel]
        if not recipient:
            continue
        messages.append(
            MessageQueue(
                organization_id=organization_id,
                shipment_id=shipment.id,
                timeline_event_id=timeline_event.id,
                channel=channel,
                recipient=recipient,
                subject=subject if channel == "email" else None,
                body_text=body_text,
                body_html=body_html if channel == "email" else None,
                status="queued",
                attempt_count=0,
                max_attempts=5,
                next_attempt_at=datetime.utcnow(),
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow(),
            )
        )
    db.add_all(messages)
    return len(messages)


def _twilio_sender_and_recipient(
    channel: str,
    recipient: str,
) -> tuple[str, str]:
    if channel == "whatsapp":
        sender = os.getenv("TWILIO_WHATSAPP_FROM")
        if not sender:
            raise RuntimeError("TWILIO_WHATSAPP_FROM must be configured")
        formatted_sender = (
            sender if sender.startswith("whatsapp:") else f"whatsapp:{sender}"
        )
        formatted_recipient = (
            recipient
            if recipient.startswith("whatsapp:")
            else f"whatsapp:{recipient}"
        )
        return formatted_sender, formatted_recipient

    sender = os.getenv("TWILIO_FROM_NUMBER")
    if not sender:
        raise RuntimeError("TWILIO_FROM_NUMBER must be configured")
    return sender, recipient.removeprefix("whatsapp:")


def _send_twilio_message(message: MessageQueue) -> str:
    account_sid = os.getenv("TWILIO_ACCOUNT_SID")
    auth_token = os.getenv("TWILIO_AUTH_TOKEN")
    if not account_sid or not auth_token:
        raise RuntimeError("Twilio account credentials must be configured")
    sender, recipient = _twilio_sender_and_recipient(
        message.channel,
        message.recipient,
    )

    endpoint = (
        "https://api.twilio.com/2010-04-01/Accounts/"
        f"{account_sid}/Messages.json"
    )
    payload_fields = {
        "From": sender,
        "To": recipient,
    }
    if message.channel == "whatsapp":
        content_sid = os.getenv("TWILIO_WHATSAPP_CONTENT_SID")
        if not content_sid:
            raise RuntimeError(
                "TWILIO_WHATSAPP_CONTENT_SID must be configured"
            )
        payload_fields["ContentSid"] = content_sid
        payload_fields["ContentVariables"] = json.dumps(
            {"1": message.body_text}
        )
    else:
        payload_fields["Body"] = message.body_text
    payload = urlencode(payload_fields).encode()
    authorization = base64.b64encode(
        f"{account_sid}:{auth_token}".encode()
    ).decode()
    request = Request(
        endpoint,
        data=payload,
        headers={
            "Authorization": f"Basic {authorization}",
            "Content-Type": "application/x-www-form-urlencoded",
        },
        method="POST",
    )
    try:
        with urlopen(request, timeout=30) as response:
            result = json.loads(response.read().decode())
    except HTTPError as error:
        response_body = error.read().decode(errors="replace")
        try:
            detail = json.loads(response_body).get("message")
        except ValueError:
            detail = None
        raise RuntimeError(
            detail or f"Twilio rejected the message (HTTP {error.code})"
        ) from error

    provider_id = result.get("sid")
    if not provider_id:
        raise RuntimeError("Twilio response did not contain a message SID")
    return provider_id


def _deliver_message(message: MessageQueue) -> str | None:
    if message.channel == "email":
        if not message.subject or not message.body_html:
            raise RuntimeError("Queued email is missing its subject or HTML body")
        _send_email(
            message.recipient,
            message.subject,
            message.body_text,
            message.body_html,
        )
        return None
    if message.channel in {"sms", "whatsapp"}:
        return _send_twilio_message(message)
    raise RuntimeError(f"Unsupported message channel: {message.channel}")


def _retry_delay(attempt_count: int) -> timedelta:
    seconds = min(60 * (2 ** max(attempt_count - 1, 0)), int(MAX_RETRY_DELAY.total_seconds()))
    return timedelta(seconds=seconds)


def dispatch_queued_messages(
    db: Session,
    now: datetime | None = None,
) -> dict[str, int]:
    current_time = now or datetime.utcnow()
    available_channels = {
        channel
        for channel in selected_shipment_alert_channels()
        if _channel_is_deliverable(channel)
    }
    summary = {"sent": 0, "retried": 0, "failed": 0}
    if not available_channels:
        return summary

    stale_claims = (
        db.query(MessageQueue)
        .filter(
            MessageQueue.status == "sending",
            MessageQueue.updated_at <= current_time - STALE_CLAIM_TIMEOUT,
        )
        .all()
    )
    for message in stale_claims:
        message.status = (
            "queued" if message.attempt_count < message.max_attempts else "failed"
        )
        message.next_attempt_at = current_time
        message.updated_at = current_time
        message.last_error = "Delivery claim expired before completion"
    db.flush()

    due_messages = (
        db.query(MessageQueue)
        .filter(
            MessageQueue.status == "queued",
            MessageQueue.next_attempt_at <= current_time,
            MessageQueue.channel.in_(available_channels),
        )
        .order_by(MessageQueue.next_attempt_at, MessageQueue.id)
        .with_for_update(skip_locked=True)
        .limit(QUEUE_BATCH_SIZE)
        .all()
    )
    message_ids = [message.id for message in due_messages]
    for message in due_messages:
        message.status = "sending"
        message.attempt_count += 1
        message.updated_at = current_time
    db.commit()

    for message_id in message_ids:
        message = db.get(MessageQueue, message_id)
        if message is None:
            continue
        try:
            provider_message_id = _deliver_message(message)
        except (OSError, RuntimeError, ValueError, smtplib.SMTPException) as error:
            message.last_error = str(error)[:1000]
            message.updated_at = datetime.utcnow()
            if message.attempt_count >= message.max_attempts:
                message.status = "failed"
                summary["failed"] += 1
            else:
                message.status = "queued"
                message.next_attempt_at = (
                    current_time + _retry_delay(message.attempt_count)
                )
                summary["retried"] += 1
            db.commit()
            logger.warning(
                "Queued notification %s failed on attempt %s: %s",
                message.id,
                message.attempt_count,
                error,
            )
            continue

        message.status = "sent"
        message.provider_message_id = provider_message_id
        message.sent_at = datetime.utcnow()
        message.updated_at = message.sent_at
        message.last_error = None
        db.commit()
        summary["sent"] += 1
    return summary


def _dispatch_in_session() -> dict[str, int]:
    db = SessionLocal()
    try:
        return dispatch_queued_messages(db)
    except SQLAlchemyError:
        db.rollback()
        raise
    finally:
        db.close()


async def run_message_queue_scheduler() -> None:
    while True:
        await asyncio.sleep(QUEUE_POLL_SECONDS)
        try:
            await asyncio.to_thread(_dispatch_in_session)
        except SQLAlchemyError:
            logger.exception("Shipment notification queue dispatch failed")
