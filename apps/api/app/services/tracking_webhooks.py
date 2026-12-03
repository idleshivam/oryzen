import re
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any


@dataclass(frozen=True)
class NormalizedTrackingEvent:
    provider: str
    external_event_id: str | None
    shipment_reference: str | None
    bill_of_lading: str | None
    container_number: str | None
    event_code: str | None
    event_name: str
    normalized_event: str
    occurred_at: datetime
    location: str | None
    raw_payload: dict[str, Any]


FIELD_ALIASES = {
    "provider": ("provider", "providername", "source", "trackingprovider"),
    "event_id": (
        "eventid",
        "externaleventid",
        "carriereventid",
        "trackingeventid",
        "eventreference",
    ),
    "shipment_reference": (
        "shipmentreference",
        "shipmentref",
        "referenceno",
        "shipmentnumber",
        "bookingreference",
    ),
    "bill_of_lading": (
        "billoflading",
        "billofladingnumber",
        "bl",
        "blnumber",
    ),
    "container_number": (
        "containernumber",
        "equipmentreference",
        "equipmentnumber",
        "equipmentid",
        "container",
    ),
    "event_code": (
        "eventcode",
        "carrierstatuscode",
        "carriereventcode",
        "statuscode",
        "code",
    ),
    "event_name": (
        "eventname",
        "eventtype",
        "milestone",
        "status",
        "eventdescription",
        "description",
    ),
    "occurred_at": (
        "eventtime",
        "eventdatetime",
        "eventdate",
        "eventtimestamp",
        "occurredat",
        "timestamp",
    ),
    "location": (
        "eventlocation",
        "location",
        "facility",
        "terminal",
    ),
}


def _normalize_key(value: str) -> str:
    return re.sub(r"[^a-z0-9]", "", value.casefold())


def _flatten_mapping(
    value: dict[str, Any],
    flattened: dict[str, Any],
) -> None:
    for key, item in value.items():
        flattened[_normalize_key(key)] = item
        if isinstance(item, dict):
            _flatten_mapping(item, flattened)


def _find_value(
    flattened: dict[str, Any],
    field: str,
) -> Any:
    for alias in FIELD_ALIASES[field]:
        value = flattened.get(alias)
        if value is not None:
            if isinstance(value, dict):
                nested_value = _string_value(value)
                if nested_value is not None:
                    return nested_value
                continue
            return value
    return None


def _string_value(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, dict):
        for key in (
            "name",
            "label",
            "value",
            "displayName",
            "unLocode",
            "number",
            "reference",
            "containerNumber",
            "container_number",
            "shipmentReference",
            "reference_no",
        ):
            if key in value:
                return _string_value(value[key])
        return None
    text = str(value).strip()
    return text or None


def _parse_event_time(value: Any) -> datetime:
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, (int, float)):
        epoch = value / 1000 if value > 10_000_000_000 else value
        try:
            parsed = datetime.fromtimestamp(epoch, tz=timezone.utc)
        except (OverflowError, OSError, ValueError) as error:
            raise ValueError("event timestamp is outside the supported range") from error
    elif isinstance(value, str):
        cleaned = value.strip()
        try:
            parsed = datetime.fromisoformat(cleaned.replace("Z", "+00:00"))
        except ValueError:
            try:
                epoch = float(cleaned)
                if epoch > 10_000_000_000:
                    epoch /= 1000
                parsed = datetime.fromtimestamp(epoch, tz=timezone.utc)
            except (ValueError, OverflowError, OSError) as error:
                raise ValueError("event timestamp must be ISO-8601 or Unix time") from error
    else:
        raise ValueError("event timestamp is required")

    if parsed.tzinfo is not None:
        parsed = parsed.astimezone(timezone.utc).replace(tzinfo=None)
    return parsed


def _normalize_event(code: str | None, name: str | None) -> str:
    candidates = [
        re.sub(r"[^a-z0-9]", "", value.casefold())
        for value in (code, name)
        if value
    ]

    if any(
        candidate in {"emptyreturned", "emptyreturn", "emptyin", "eret"}
        or "emptyreturned" in candidate
        or "emptyreturn" in candidate
        for candidate in candidates
    ):
        return "empty_returned"
    if any(
        candidate in {"gtot", "gateout", "outgate"}
        or "gateout" in candidate
        for candidate in candidates
    ):
        return "gate_out"
    if any(
        candidate in {"gtin", "gatein", "ingate"}
        or "gatein" in candidate
        for candidate in candidates
    ):
        return "gate_in"
    if any(
        candidate in {"depa", "vesseldeparture", "vesseldeparted", "departure"}
        or "vesseldepart" in candidate
        for candidate in candidates
    ):
        return "vessel_departure"
    if any(
        candidate in {"disc", "discharged", "vesseldischarge"}
        or "discharg" in candidate
        for candidate in candidates
    ):
        return "discharged"
    raise ValueError("unsupported carrier event code or name")


def _event_objects(payload: dict[str, Any]) -> list[tuple[dict[str, Any], dict[str, Any]]]:
    for wrapper in ("data", "payload", "trackingEvent", "tracking_event"):
        nested = payload.get(wrapper)
        if isinstance(nested, dict):
            parent = {
                key: value
                for key, value in payload.items()
                if key != wrapper
            }
            return _event_objects({**parent, **nested})
        if isinstance(nested, list):
            parent = {
                key: value
                for key, value in payload.items()
                if key != wrapper
            }
            if not nested or not all(isinstance(item, dict) for item in nested):
                raise ValueError(f"{wrapper} must contain event objects")
            return [(parent, item) for item in nested]

    parent = {key: value for key, value in payload.items() if key not in {"event", "events"}}
    batch = payload.get("events")
    if batch is not None:
        if not isinstance(batch, list) or not batch:
            raise ValueError("events must be a non-empty array")
        if not all(isinstance(item, dict) for item in batch):
            raise ValueError("each event in events must be an object")
        return [(parent, item) for item in batch]
    nested_event = payload.get("event")
    if nested_event is not None:
        if not isinstance(nested_event, dict):
            raise ValueError("event must be an object")
        return [(parent, nested_event)]
    return [({}, payload)]


def normalize_tracking_payload(
    payload: dict[str, Any],
) -> list[NormalizedTrackingEvent]:
    events = []
    for parent, event in _event_objects(payload):
        flattened: dict[str, Any] = {}
        _flatten_mapping(parent, flattened)
        _flatten_mapping(event, flattened)

        provider = _string_value(_find_value(flattened, "provider")) or "custom"
        external_id = _string_value(_find_value(flattened, "event_id"))
        shipment_reference = _string_value(
            _find_value(flattened, "shipment_reference")
        )
        bill_of_lading = _string_value(
            _find_value(flattened, "bill_of_lading")
        )
        container_number = _string_value(
            _find_value(flattened, "container_number")
        )
        event_code = _string_value(_find_value(flattened, "event_code"))
        event_name = _string_value(_find_value(flattened, "event_name"))
        if not event_name:
            event_name = event_code
        if not event_name:
            raise ValueError("event code or name is required")
        occurred_at = _parse_event_time(_find_value(flattened, "occurred_at"))
        location = _string_value(_find_value(flattened, "location"))
        normalized_event = _normalize_event(event_code, event_name)

        if not shipment_reference and not bill_of_lading and not container_number:
            raise ValueError(
                "shipment_reference, bill_of_lading, or container_number is required"
            )

        raw_payload = dict(parent)
        raw_payload.update(event)
        events.append(
            NormalizedTrackingEvent(
                provider=provider[:100],
                external_event_id=external_id[:255] if external_id else None,
                shipment_reference=shipment_reference,
                bill_of_lading=bill_of_lading,
                container_number=container_number,
                event_code=event_code[:100] if event_code else None,
                event_name=event_name[:255],
                normalized_event=normalized_event,
                occurred_at=occurred_at,
                location=location[:255] if location else None,
                raw_payload=raw_payload,
            )
        )
    return events
