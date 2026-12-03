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
from app.models.customer import Customer
from app.models.customer_notification_preference import (
    CustomerNotificationPreference,
)
from app.models.employee import Employee
from app.models.job import Job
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
UNCONFIGURED_PROVIDER_DELAY = timedelta(minutes=5)


class DeliveryFailure(RuntimeError):
    def __init__(self, message: str, retryable: bool):
        super().__init__(message)
        self.retryable = retryable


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
                recipient_type="customer",
                recipient_customer_id=customer.id,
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
            try:
                result = json.loads(response.read().decode())
            except (UnicodeDecodeError, json.JSONDecodeError) as error:
                raise DeliveryFailure(
                    "Twilio returned an invalid response.",
                    retryable=True,
                ) from error
    except HTTPError as error:
        raise DeliveryFailure(
            f"Twilio returned HTTP {error.code}.",
            retryable=error.code == 429 or error.code >= 500,
        ) from error

    if not isinstance(result, dict):
        raise DeliveryFailure(
            "Twilio returned an unexpected response.",
            retryable=True,
        )
    provider_id = result.get("sid")
    if not isinstance(provider_id, str) or not provider_id.strip():
        raise DeliveryFailure(
            "Twilio response did not contain a message SID.",
            retryable=True,
        )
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
    seconds = min(
        60 * (2 ** max(attempt_count - 1, 0)),
        int(MAX_RETRY_DELAY.total_seconds()),
    )
    return timedelta(seconds=seconds)


def _normalized_recipient(channel: str, recipient: str) -> str:
    value = recipient.strip()
    if channel == "email":
        return value.casefold()
    return value.removeprefix("whatsapp:")


def _delivery_suppression_reason(
    db: Session,
    message: MessageQueue,
) -> str | None:
    if message.channel not in SUPPORTED_CHANNELS:
        return "Unsupported notification channel."
    if message.channel not in selected_shipment_alert_channels():
        return "Shipment alerts are disabled for this channel."

    if message.recipient_type == "employee":
        if message.recipient_employee_id is None:
            return "Internal notification has no employee recipient."
        employee = (
            db.query(Employee)
            .filter(
                Employee.id == message.recipient_employee_id,
                Employee.organization_id == message.organization_id,
            )
            .first()
        )
        if employee is None:
            return "Employee recipient is not available in this organization."
        if (
            message.channel == "email"
            and _normalized_recipient(message.channel, employee.email)
            != _normalized_recipient(message.channel, message.recipient)
        ):
            return "Employee contact changed since notification was queued."
        return None

    if message.recipient_type != "customer":
        return "Unsupported notification recipient type."

    customer_query = (
        db.query(Customer)
        .join(Job, Job.customer_id == Customer.id)
        .join(Shipment, Shipment.job_id == Job.id)
        .filter(
            Shipment.id == message.shipment_id,
            Job.organization_id == message.organization_id,
            Customer.organization_id == message.organization_id,
        )
    )
    if message.recipient_customer_id is not None:
        customer_query = customer_query.filter(
            Customer.id == message.recipient_customer_id
        )
    customer = customer_query.first()
    if customer is None:
        return "Customer recipient is not available in this organization."

    contact = customer.email if message.channel == "email" else customer.phone
    if not contact:
        return "Customer contact is no longer available."
    if _normalized_recipient(message.channel, contact) != _normalized_recipient(
        message.channel,
        message.recipient,
    ):
        return "Customer contact changed since notification was queued."

    preference = (
        db.query(CustomerNotificationPreference)
        .filter(
            CustomerNotificationPreference.organization_id
            == message.organization_id,
            CustomerNotificationPreference.customer_id == customer.id,
            CustomerNotificationPreference.channel == message.channel,
        )
        .first()
    )
    if message.channel in {"sms", "whatsapp"} and preference is not None and (
        preference.consent_status == "revoked"
        or preference.revoked_at is not None
    ):
        return f"Customer has no active {message.channel.upper()} consent."
    if preference is not None and not preference.enabled:
        return "Customer disabled this notification channel."

    if message.channel == "email":
        if preference is not None and (
            preference.consent_status == "revoked"
            or preference.revoked_at is not None
        ):
            return "Customer email consent has been revoked."
        return None

    if (
        preference is None
        or preference.consent_status != "active"
        or preference.consented_at is None
        or not preference.consent_recipient
        or _normalized_recipient(message.channel, preference.consent_recipient)
        != _normalized_recipient(message.channel, contact)
        or not preference.consent_source
        or preference.revoked_at is not None
    ):
        return f"Customer has no active {message.channel.upper()} consent."
    return None


def _claim_due_messages(
    db: Session,
    current_time: datetime,
    commit: bool = True,
) -> list[int]:
    stale_claims = (
        db.query(MessageQueue)
        .filter(
            MessageQueue.status == "sending",
            MessageQueue.updated_at <= current_time - STALE_CLAIM_TIMEOUT,
        )
        .with_for_update(skip_locked=True)
        .all()
    )
    for message in stale_claims:
        message.status = (
            "queued" if message.attempt_count < message.max_attempts else "failed"
        )
        message.next_attempt_at = current_time
        message.updated_at = current_time
        message.last_error = "Delivery claim expired before completion."

    due_messages = (
        db.query(MessageQueue)
        .filter(
            MessageQueue.status == "queued",
            MessageQueue.next_attempt_at <= current_time,
            MessageQueue.channel.in_(SUPPORTED_CHANNELS),
        )
        .order_by(MessageQueue.next_attempt_at, MessageQueue.id)
        .with_for_update(skip_locked=True)
        .limit(QUEUE_BATCH_SIZE)
        .all()
    )
    message_ids = [message.id for message in due_messages]
    for message in due_messages:
        message.status = "sending"
        message.updated_at = current_time
    if commit:
        db.commit()
    return message_ids


def _retryable_delivery_error(error: Exception) -> bool:
    if isinstance(error, DeliveryFailure):
        return error.retryable
    if isinstance(
        error,
        (smtplib.SMTPAuthenticationError, smtplib.SMTPNotSupportedError),
    ):
        return False
    if isinstance(error, smtplib.SMTPResponseException):
        code = error.smtp_code
        return code is not None and 400 <= code < 500
    if isinstance(
        error,
        (
            URLError,
            TimeoutError,
            ConnectionError,
            OSError,
            smtplib.SMTPServerDisconnected,
        ),
    ):
        return True
    if isinstance(error, (RuntimeError, ValueError, smtplib.SMTPException)):
        return False
    return True


def _safe_delivery_error(error: Exception) -> str:
    if isinstance(error, DeliveryFailure):
        return str(error)[:200]
    if isinstance(error, smtplib.SMTPAuthenticationError):
        return "Email provider authentication failed."
    if isinstance(error, smtplib.SMTPResponseException):
        return f"Email provider returned SMTP code {error.smtp_code}."
    if isinstance(error, (URLError, OSError, TimeoutError, ConnectionError)):
        return "Notification provider connection failed."
    return f"Unexpected notification provider error ({type(error).__name__})."


def dispatch_queued_messages(
    db: Session,
    now: datetime | None = None,
) -> dict[str, int]:
    current_time = now or datetime.utcnow()
    summary = {
        "sent": 0,
        "retried": 0,
        "failed": 0,
        "suppressed": 0,
        "deferred": 0,
    }
    message_ids = _claim_due_messages(db, current_time)

    for message_id in message_ids:
        message = db.get(MessageQueue, message_id)
        if message is None:
            continue

        suppression_reason = _delivery_suppression_reason(db, message)
        if suppression_reason is not None:
            message.status = "suppressed"
            message.last_error = suppression_reason
            message.suppressed_at = datetime.utcnow()
            message.updated_at = message.suppressed_at
            db.commit()
            summary["suppressed"] += 1
            continue

        if not _channel_is_deliverable(message.channel):
            message.status = "queued"
            message.next_attempt_at = current_time + UNCONFIGURED_PROVIDER_DELAY
            message.last_error = (
                "Delivery provider is not configured for this channel."
            )
            message.updated_at = datetime.utcnow()
            db.commit()
            summary["deferred"] += 1
            continue

        message.attempt_count += 1
        message.updated_at = datetime.utcnow()
        db.commit()
        try:
            provider_message_id = _deliver_message(message)
        except Exception as error:
            message.last_error = _safe_delivery_error(error)
            message.updated_at = datetime.utcnow()
            if (
                not _retryable_delivery_error(error)
                or message.attempt_count >= message.max_attempts
            ):
                message.status = "failed"
                summary["failed"] += 1
            else:
                message.status = "queued"
                retry_time = max(current_time, datetime.utcnow())
                message.next_attempt_at = (
                    retry_time + _retry_delay(message.attempt_count)
                )
                summary["retried"] += 1
            db.commit()
            logger.warning(
                "Queued notification %s on channel %s failed on attempt %s (%s).",
                message.id,
                message.channel,
                message.attempt_count,
                type(error).__name__,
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
        try:
            await asyncio.to_thread(_dispatch_in_session)
        except asyncio.CancelledError:
            raise
        except Exception as error:
            logger.error(
                "Shipment notification queue dispatch failed (%s).",
                type(error).__name__,
            )
        await asyncio.sleep(QUEUE_POLL_SECONDS)
