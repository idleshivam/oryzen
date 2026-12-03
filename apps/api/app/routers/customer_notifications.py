from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.auth import get_db, require_permission
from app.models.customer import Customer
from app.models.customer_notification_preference import (
    CustomerNotificationPreference,
)
from app.models.employee import Employee
from app.schemas.notification_preference import (
    NotificationChannel,
    NotificationConsentCreate,
    NotificationPreferenceResponse,
    NotificationPreferenceUpdate,
)


router = APIRouter(tags=["customer notification preferences"])
CHANNELS: tuple[NotificationChannel, ...] = ("email", "sms", "whatsapp")


def _get_customer(
    db: Session,
    customer_id: int,
    organization_id: int,
) -> Customer:
    customer = (
        db.query(Customer)
        .filter(
            Customer.id == customer_id,
            Customer.organization_id == organization_id,
        )
        .first()
    )
    if customer is None:
        raise HTTPException(status_code=404, detail="Customer not found")
    return customer


def _get_or_create_preference(
    db: Session,
    customer: Customer,
    channel: NotificationChannel,
) -> CustomerNotificationPreference:
    preference = (
        db.query(CustomerNotificationPreference)
        .filter(
            CustomerNotificationPreference.organization_id
            == customer.organization_id,
            CustomerNotificationPreference.customer_id == customer.id,
            CustomerNotificationPreference.channel == channel,
        )
        .first()
    )
    if preference is not None:
        return preference

    preference = CustomerNotificationPreference(
        organization_id=customer.organization_id,
        customer_id=customer.id,
        channel=channel,
    )
    db.add(preference)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        preference = (
            db.query(CustomerNotificationPreference)
            .filter(
                CustomerNotificationPreference.organization_id
                == customer.organization_id,
                CustomerNotificationPreference.customer_id == customer.id,
                CustomerNotificationPreference.channel == channel,
            )
            .first()
        )
        if preference is None:
            raise
    return preference


def _response(
    customer_id: int,
    channel: NotificationChannel,
    preference: CustomerNotificationPreference | None,
) -> NotificationPreferenceResponse:
    if preference is None:
        return NotificationPreferenceResponse(
            id=None,
            customer_id=customer_id,
            channel=channel,
            enabled=channel == "email",
            consent_status="not_provided",
            consented_at=None,
            consent_recipient=None,
            consent_source=None,
            revoked_at=None,
            created_at=None,
            updated_at=None,
        )
    return NotificationPreferenceResponse.model_validate(preference)


@router.get(
    "/customers/{customer_id}/notification-preferences",
    response_model=list[NotificationPreferenceResponse],
)
def list_customer_notification_preferences(
    customer_id: int,
    employee: Employee = Depends(require_permission("customer.view")),
    db: Session = Depends(get_db),
):
    customer = _get_customer(db, customer_id, employee.organization_id)
    preferences = {
        preference.channel: preference
        for preference in (
            db.query(CustomerNotificationPreference)
            .filter(
                CustomerNotificationPreference.organization_id
                == employee.organization_id,
                CustomerNotificationPreference.customer_id == customer.id,
            )
            .all()
        )
    }
    return [
        _response(customer.id, channel, preferences.get(channel))
        for channel in CHANNELS
    ]


@router.patch(
    "/customers/{customer_id}/notification-preferences/{channel}",
    response_model=NotificationPreferenceResponse,
)
def update_customer_notification_preference(
    customer_id: int,
    channel: NotificationChannel,
    payload: NotificationPreferenceUpdate,
    employee: Employee = Depends(require_permission("customer.update")),
    db: Session = Depends(get_db),
):
    customer = _get_customer(db, customer_id, employee.organization_id)
    preference = _get_or_create_preference(db, customer, channel)
    preference.enabled = payload.enabled
    preference.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(preference)
    return preference


@router.post(
    "/customers/{customer_id}/notification-preferences/{channel}/consent",
    response_model=NotificationPreferenceResponse,
    status_code=status.HTTP_200_OK,
)
def record_customer_notification_consent(
    customer_id: int,
    channel: NotificationChannel,
    payload: NotificationConsentCreate,
    employee: Employee = Depends(require_permission("customer.update")),
    db: Session = Depends(get_db),
):
    customer = _get_customer(db, customer_id, employee.organization_id)
    consent_source = payload.consent_source.strip()
    if not consent_source:
        raise HTTPException(
            status_code=422,
            detail="consent_source must contain non-whitespace characters",
        )
    consent_recipient = (
        customer.email if channel == "email" else customer.phone
    )
    if not consent_recipient or not consent_recipient.strip():
        raise HTTPException(
            status_code=422,
            detail=f"Customer has no contact for the {channel} channel",
        )
    preference = _get_or_create_preference(db, customer, channel)
    preference.enabled = True
    preference.consent_status = "active"
    preference.consented_at = datetime.utcnow()
    preference.consent_recipient = consent_recipient.strip()
    preference.consent_source = consent_source
    preference.revoked_at = None
    preference.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(preference)
    return preference


@router.post(
    "/customers/{customer_id}/notification-preferences/{channel}/revoke",
    response_model=NotificationPreferenceResponse,
)
def revoke_customer_notification_consent(
    customer_id: int,
    channel: NotificationChannel,
    employee: Employee = Depends(require_permission("customer.update")),
    db: Session = Depends(get_db),
):
    customer = _get_customer(db, customer_id, employee.organization_id)
    preference = _get_or_create_preference(db, customer, channel)
    now = datetime.utcnow()
    preference.enabled = False
    preference.consent_status = "revoked"
    preference.revoked_at = now
    preference.updated_at = now
    db.commit()
    db.refresh(preference)
    return preference
