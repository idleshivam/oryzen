import re
from datetime import datetime


DOCUMENT_FIELD_ALIASES: dict[str, dict[str, tuple[str, ...]]] = {
    "Shipping Bill": {
        "document_number": (
            "shipping bill number",
            "shipping bill no",
            "sb number",
            "sb no",
            "document number",
        ),
        "filing_date": ("filing date", "shipping bill date", "date"),
        "port_code": ("port code", "customs port", "port of filing"),
        "customs_house": ("customs house", "customs house agent"),
        "assessable_value": ("assessable value", "invoice value"),
        "duty_amount": ("duty amount", "customs duty"),
    },
    "Bill of Lading": {
        "bl": (
            "bill of lading number",
            "bill of lading no",
            "b/l number",
            "b/l no",
            "bl number",
            "bl no",
            "document number",
        ),
        "carrier": ("carrier", "shipping line"),
        "vessel": ("vessel", "vessel name"),
        "voyage_no": ("voyage number", "voyage no", "voyage"),
        "origin": ("origin", "place of receipt", "port of loading"),
        "destination": ("destination", "port of discharge", "place of delivery"),
        "etd": ("etd", "estimated departure", "departure date"),
        "eta": ("eta", "estimated arrival", "arrival date"),
        "container_count": ("container count", "number of containers"),
        "package_count": (
            "package count",
            "total packages",
            "number of packages",
            "no of packages",
            "packages",
        ),
        "container_type": ("container type",),
        "weight": ("gross weight", "weight"),
        "volume": ("volume", "measurement"),
        "consignee_name": ("consignee name", "consignee"),
        "consignee_address": ("consignee address", "delivery address"),
    },
    "Commercial Invoice": {
        "commodity": ("description of goods", "goods description", "commodity"),
        "incoterm": ("incoterm", "terms of delivery", "delivery terms"),
        "weight": ("gross weight", "weight"),
        "volume": ("volume", "measurement"),
        "assessable_value": ("invoice value", "total invoice amount", "total amount"),
        "consignee_name": ("consignee name", "consignee"),
        "consignee_address": ("consignee address", "delivery address"),
    },
    "Packing List": {
        "package_count": (
            "package count",
            "total packages",
            "number of packages",
            "no of packages",
            "packages",
            "cartons",
        ),
        "weight": ("total gross weight", "gross weight", "total weight", "weight"),
        "volume": ("total volume", "volume", "measurement"),
        "commodity": ("description of goods", "goods description", "commodity"),
        "consignee_name": ("consignee name", "consignee"),
        "consignee_address": ("consignee address", "delivery address"),
    },
    "Customs Challan": {
        "duty_amount": (
            "total duty",
            "duty payable",
            "duty amount",
            "challan amount",
            "amount payable",
        ),
    },
}


def _normalize_label(label: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", label.casefold()).strip()


def _parse_datetime(value: str) -> datetime | None:
    cleaned = value.strip()
    try:
        return datetime.fromisoformat(cleaned.replace("Z", "+00:00"))
    except ValueError:
        for date_format in ("%d/%m/%Y", "%d-%m-%Y", "%d %b %Y", "%d %B %Y"):
            try:
                return datetime.strptime(cleaned, date_format)
            except ValueError:
                continue
    return None


def _parse_number(value: str) -> float | None:
    cleaned = re.sub(r"[^\d,.-]", "", value).replace(",", "")
    try:
        return float(cleaned)
    except ValueError:
        return None


def _read_labeled_values(text: str) -> dict[str, str]:
    values: dict[str, str] = {}
    for line in text.splitlines():
        match = re.match(r"^\s*([A-Za-z][A-Za-z0-9 /()._-]{1,60})\s*[:=]\s*(.*?)\s*$", line)
        if match and match.group(2):
            values[_normalize_label(match.group(1))] = match.group(2)
    return values


def extract_document_fields(
    doc_type: str, text: str
) -> dict[str, str | int | float | datetime]:
    """Extract supported labeled values from OCR or plain-text document content."""
    labeled_values = _read_labeled_values(text)
    extracted: dict[str, str | int | float | datetime] = {}

    for field, aliases in DOCUMENT_FIELD_ALIASES[doc_type].items():
        raw_value = next(
            (
                labeled_values[normalized_alias]
                for alias in aliases
                if (normalized_alias := _normalize_label(alias)) in labeled_values
            ),
            None,
        )
        if raw_value is None:
            continue

        if field in {"etd", "eta", "filing_date"}:
            parsed_value = _parse_datetime(raw_value)
        elif field in {"assessable_value", "duty_amount"}:
            parsed_value = _parse_number(raw_value)
        elif field in {"container_count", "package_count"}:
            count = re.search(r"\d+", raw_value)
            parsed_value = int(count.group()) if count else None
        else:
            parsed_value = raw_value.strip()

        if parsed_value is not None and parsed_value != "":
            extracted[field] = parsed_value

    return extracted
