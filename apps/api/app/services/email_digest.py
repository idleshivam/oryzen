import asyncio
import html
import logging
import os
import smtplib
import ssl
from datetime import date, datetime, time, timedelta, timezone
from email.message import EmailMessage

from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session, selectinload

from app.database import SessionLocal
from app.models.client_portal import EmailDigestDelivery
from app.models.customs import CustomsClearance
from app.models.employee import Employee
from app.models.job import Job
from app.models.organization import Organization
from app.models.role import Role
from app.models.shipment import Shipment
from app.services.container_clocks import (
    clock_escalation,
    clock_penalty_exposure,
)
from app.services.customs_readiness import (
    build_document_checklist,
    customs_are_cleared,
    customs_duties_match,
)


logger = logging.getLogger(__name__)
DELIVERY_CLAIM_TIMEOUT = timedelta(minutes=30)
CUSTOMS_STATUSES = {
    "At Port",
    "Customs Filing Pending",
    "Export Customs",
    "Import Customs",
}


def email_digest_configured() -> bool:
    return (
        os.getenv("EMAIL_DIGEST_ENABLED", "true").casefold() == "true"
        and bool(os.getenv("SMTP_HOST"))
        and bool(os.getenv("SMTP_FROM"))
    )


def _deadline_seconds_remaining(deadline: datetime, now: datetime) -> float:
    deadline_utc = (
        deadline.astimezone(timezone.utc)
        if deadline.tzinfo
        else deadline.replace(tzinfo=timezone.utc)
    )
    now_utc = (
        now.astimezone(timezone.utc)
        if now.tzinfo
        else now.replace(tzinfo=timezone.utc)
    )
    return (deadline_utc - now_utc).total_seconds()


def _format_deadline(deadline: datetime, now: datetime) -> str:
    if _deadline_seconds_remaining(deadline, now) <= 0:
        return "overdue"
    return f"expires at {deadline:%Y-%m-%d %H:%M} UTC"


def _container_deadline_rows(
    shipment: Shipment,
    now: datetime,
) -> list[dict[str, str]]:
    rows = []
    for container in shipment.containers:
        demurrage_deadline = (
            container.demurrage_free_until or container.last_free_date
        )
        if (
            demurrage_deadline is not None
            and container.gated_out_date is None
            and _deadline_seconds_remaining(demurrage_deadline, now) < 48 * 3600
        ):
            rows.append(
                {
                    "shipment": shipment.reference_no,
                    "container": container.container_number,
                    "clock": "Demurrage",
                    "deadline": _format_deadline(demurrage_deadline, now),
                    "severity": clock_escalation(
                        demurrage_deadline,
                        completed_at=container.gated_out_date,
                        now=now,
                    )
                    or "WARNING",
                    "exposure": (
                        f"{container.rate_currency} "
                        f"{clock_penalty_exposure(demurrage_deadline, container.daily_demurrage_rate, now=now):.2f}"
                    ),
                }
            )

        detention_deadline = container.detention_free_until
        if (
            detention_deadline is not None
            and container.empty_return_date is None
            and _deadline_seconds_remaining(detention_deadline, now) < 48 * 3600
        ):
            rows.append(
                {
                    "shipment": shipment.reference_no,
                    "container": container.container_number,
                    "clock": "Detention",
                    "deadline": _format_deadline(detention_deadline, now),
                    "severity": clock_escalation(
                        detention_deadline,
                        completed_at=container.empty_return_date,
                        now=now,
                    )
                    or "WARNING",
                    "exposure": (
                        f"{container.rate_currency} "
                        f"{clock_penalty_exposure(detention_deadline, container.daily_detention_rate, now=now):.2f}"
                    ),
                }
            )
    return rows


def _compliance_hold(shipment: Shipment) -> list[str]:
    clearance = shipment.customs_clearance
    has_customs_work = (
        shipment.status in CUSTOMS_STATUSES
        or (
            clearance is not None
            and clearance.duty_amount is not None
            and clearance.duty_amount > 0
            and clearance.duty_paid_at is None
        )
    )
    if not has_customs_work:
        return []

    direction = (
        clearance.filing_type
        if clearance
        else ("Export" if shipment.status == "Export Customs" else "Import")
    )
    checklist = build_document_checklist(direction, shipment.documents)
    reasons = []
    if checklist["missing_documents"]:
        reasons.append(
            "Documents pending: " + ", ".join(checklist["missing_documents"])
        )
    if not customs_duties_match(clearance):
        reasons.append("Duty calculation/challan is incomplete or unmatched")
    if clearance is None:
        reasons.append("Customs filing record is missing")
    else:
        status_name = clearance.status.casefold()
        if (
            clearance.duty_amount is not None
            and clearance.duty_amount > 0
            and clearance.duty_paid_at is None
            and status_name not in {"duty paid", "out of charge"}
        ):
            reasons.append("Assessed customs duty is unpaid")
        if (
            clearance.out_of_charge_at is None
            and status_name != "out of charge"
        ):
            reasons.append("Out of Charge has not been recorded")
        if customs_are_cleared(clearance, shipment.documents):
            return []
    return reasons


def build_digest_content(
    db: Session,
    organization_id: int,
    digest_date: date,
    now: datetime | None = None,
) -> tuple[str, str, str]:
    current_time = now or datetime.utcnow()
    shipments = (
        db.query(Shipment)
        .join(Job, Shipment.job_id == Job.id)
        .options(
            selectinload(Shipment.customs_clearance).selectinload(
                CustomsClearance.duty_line_items
            ),
            selectinload(Shipment.documents),
            selectinload(Shipment.containers),
        )
        .filter(
            Job.organization_id == organization_id,
            Shipment.status != "Delivered",
        )
        .order_by(Shipment.eta.asc(), Shipment.reference_no.asc())
        .all()
    )

    active_rows = [
        {
            "reference": shipment.reference_no,
            "status": shipment.status,
            "route": f"{shipment.origin} -> {shipment.destination}",
            "eta": shipment.eta.strftime("%Y-%m-%d") if shipment.eta else "—",
        }
        for shipment in shipments
    ]
    deadline_rows = [
        row
        for shipment in shipments
        for row in _container_deadline_rows(shipment, current_time)
    ]
    hold_rows = [
        row
        for shipment in shipments
        if (reasons := _compliance_hold(shipment))
        for row in [
            {
                "reference": shipment.reference_no,
                "status": shipment.status,
                "reasons": reasons,
            }
        ]
    ]

    subject = f"Daily shipment status digest — {digest_date.isoformat()}"
    text_lines = [
        f"Daily shipment status digest — {digest_date.isoformat()}",
        "",
        f"Active shipments: {len(active_rows)}",
        f"Container clocks expiring within 48 hours or overdue: {len(deadline_rows)}",
        f"Compliance holds: {len(hold_rows)}",
        "",
        "ACTIVE SHIPMENTS",
    ]
    text_lines.extend(
        f"{row['reference']} | {row['status']} | {row['route']} | ETA {row['eta']}"
        for row in active_rows
    )
    if not active_rows:
        text_lines.append("No active shipments.")
    text_lines.extend(["", "DEMURRAGE / DETENTION ALERTS"])
    text_lines.extend(
        f"{row['severity']} | {row['shipment']} | {row['container']} | "
        f"{row['clock']} {row['deadline']} | Exposure {row['exposure']}"
        for row in deadline_rows
    )
    if not deadline_rows:
        text_lines.append("No container clocks require attention.")
    text_lines.extend(["", "COMPLIANCE HOLDS"])
    text_lines.extend(
        f"{row['reference']} | {row['status']} | {'; '.join(row['reasons'])}"
        for row in hold_rows
    )
    if not hold_rows:
        text_lines.append("No compliance holds.")

    def render_table(headers: tuple[str, ...], rows: list[tuple[str, ...]]) -> str:
        header_html = "".join(f"<th>{html.escape(value)}</th>" for value in headers)
        body_html = "".join(
            "<tr>" + "".join(f"<td>{html.escape(value)}</td>" for value in row) + "</tr>"
            for row in rows
        )
        if not rows:
            body_html = (
                f'<tr><td colspan="{len(headers)}">No items.</td></tr>'
            )
        return (
            '<table style="border-collapse:collapse;width:100%;margin:12px 0">'
            f"<thead><tr>{header_html}</tr></thead><tbody>{body_html}</tbody></table>"
        )

    active_html = render_table(
        ("Shipment", "Status", "Route", "ETA"),
        [
            (row["reference"], row["status"], row["route"], row["eta"])
            for row in active_rows
        ],
    )
    deadline_html = render_table(
        ("Priority", "Shipment", "Container", "Clock", "Deadline", "Exposure"),
        [
            (
                row["severity"],
                row["shipment"],
                row["container"],
                row["clock"],
                row["deadline"],
                row["exposure"],
            )
            for row in deadline_rows
        ],
    )
    holds_html = render_table(
        ("Shipment", "Status", "Hold"),
        [
            (row["reference"], row["status"], "; ".join(row["reasons"]))
            for row in hold_rows
        ],
    )
    body = (
        "<html><body style=\"font-family:Arial,sans-serif;color:#1f2937\">"
        f"<h1>{html.escape(subject)}</h1>"
        f"<p>Active shipments: {len(active_rows)} · Container alerts: "
        f"{len(deadline_rows)} · Compliance holds: {len(hold_rows)}</p>"
        "<h2>Active shipments</h2>"
        f"{active_html}<h2>Demurrage / detention alerts</h2>"
        f"{deadline_html}<h2>Compliance holds</h2>{holds_html}"
        "</body></html>"
    )
    return subject, "\n".join(text_lines), body


def _claim_delivery(
    db: Session,
    organization_id: int,
    digest_date: date,
    recipient: str,
) -> int | None:
    now = datetime.utcnow()
    delivery = (
        db.query(EmailDigestDelivery)
        .filter(
            EmailDigestDelivery.organization_id == organization_id,
            EmailDigestDelivery.digest_date == digest_date,
            EmailDigestDelivery.recipient == recipient,
        )
        .with_for_update()
        .first()
    )
    if delivery and delivery.status == "sent":
        db.commit()
        return None
    if (
        delivery
        and delivery.status == "sending"
        and delivery.attempted_at > now - DELIVERY_CLAIM_TIMEOUT
    ):
        db.commit()
        return None

    if delivery is None:
        delivery = EmailDigestDelivery(
            organization_id=organization_id,
            digest_date=digest_date,
            recipient=recipient,
            status="sending",
            attempts=1,
            attempted_at=now,
        )
        db.add(delivery)
    else:
        delivery.status = "sending"
        delivery.attempts += 1
        delivery.attempted_at = now
        delivery.error_message = None

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = (
            db.query(EmailDigestDelivery)
            .filter(
                EmailDigestDelivery.organization_id == organization_id,
                EmailDigestDelivery.digest_date == digest_date,
                EmailDigestDelivery.recipient == recipient,
            )
            .first()
        )
        if existing is None:
            db.rollback()
            raise
        db.commit()
        return None
    return delivery.id


def _send_email(
    recipient: str,
    subject: str,
    plain_text: str,
    html_content: str,
) -> None:
    host = os.getenv("SMTP_HOST")
    sender = os.getenv("SMTP_FROM")
    if not host or not sender:
        raise RuntimeError("SMTP_HOST and SMTP_FROM must be configured")
    try:
        port = int(os.getenv("SMTP_PORT", "587"))
    except ValueError as error:
        raise RuntimeError("SMTP_PORT must be an integer") from error

    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = sender
    message["To"] = recipient
    message.set_content(plain_text)
    message.add_alternative(html_content, subtype="html")

    with smtplib.SMTP(host, port, timeout=30) as server:
        if os.getenv("SMTP_STARTTLS", "true").casefold() == "true":
            server.starttls(context=ssl.create_default_context())
        username = os.getenv("SMTP_USER")
        password = os.getenv("SMTP_PASSWORD")
        if username and password:
            server.login(username, password)
        server.send_message(message)


def send_daily_status_digests(
    db: Session,
    digest_date: date | None = None,
) -> dict[str, int]:
    target_date = digest_date or datetime.utcnow().date()
    summary = {"sent": 0, "skipped": 0, "failed": 0}
    organizations = db.query(Organization).order_by(Organization.id).all()

    for organization in organizations:
        recipients = [
            row[0]
            for row in (
                db.query(Employee.email)
                .join(Role, Employee.role_id == Role.id)
                .filter(
                    Employee.organization_id == organization.id,
                    Employee.status == "Active",
                    Role.organization_id == organization.id,
                    Role.name == "Admin",
                )
                .distinct()
                .order_by(Employee.email)
                .all()
            )
        ]
        if not recipients:
            logger.warning(
                "Skipping shipment digest for organization %s: no active Admin recipients",
                organization.id,
            )
            continue

        subject, plain_text, html_content = build_digest_content(
            db,
            organization.id,
            target_date,
        )
        for recipient in recipients:
            delivery_id = _claim_delivery(
                db,
                organization.id,
                target_date,
                recipient,
            )
            if delivery_id is None:
                summary["skipped"] += 1
                continue
            try:
                _send_email(recipient, subject, plain_text, html_content)
            except (
                OSError,
                RuntimeError,
                ValueError,
                smtplib.SMTPException,
            ) as error:
                delivery = db.get(EmailDigestDelivery, delivery_id)
                if delivery:
                    delivery.status = "failed"
                    delivery.error_message = str(error)[:1000]
                    db.commit()
                logger.exception(
                    "Shipment status digest delivery failed for organization %s",
                    organization.id,
                )
                summary["failed"] += 1
                continue

            delivery = db.get(EmailDigestDelivery, delivery_id)
            if delivery:
                delivery.status = "sent"
                delivery.sent_at = datetime.utcnow()
                db.commit()
            summary["sent"] += 1

    return summary


def _seconds_until_next_digest(now: datetime) -> float:
    next_run = datetime.combine(
        now.date(),
        time(hour=8),
        tzinfo=timezone.utc,
    )
    if next_run <= now:
        next_run += timedelta(days=1)
    return (next_run - now).total_seconds()


async def run_email_digest_scheduler() -> None:
    while True:
        now = datetime.now(timezone.utc)
        await asyncio.sleep(_seconds_until_next_digest(now))
        db = SessionLocal()
        try:
            send_daily_status_digests(db)
        except SQLAlchemyError:
            logger.exception("Daily shipment digest job failed")
        finally:
            db.close()
