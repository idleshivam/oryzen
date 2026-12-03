from decimal import Decimal

from app.models.customs import CustomsClearance
from app.models.document import ShipmentDocument


REQUIRED_DOCUMENTS = {
    "import": (
        "Commercial Invoice",
        "Packing List",
        "Bill of Lading",
        "Certificate of Origin",
    ),
    "export": (
        "Commercial Invoice",
        "Packing List",
        "Shipping Bill",
        "Certificate of Origin",
    ),
}


def build_document_checklist(
    filing_type: str,
    documents: list[ShipmentDocument],
) -> dict:
    direction = "Export" if filing_type.casefold() == "export" else "Import"
    required_documents = []
    for doc_type in REQUIRED_DOCUMENTS[direction.casefold()]:
        matching = [
            document
            for document in documents
            if document.doc_type.casefold() == doc_type.casefold()
        ]
        verified = next(
            (
                document
                for document in matching
                if document.status.casefold() in {"verified", "approved"}
            ),
            None,
        )
        document = verified or (matching[0] if matching else None)
        if verified:
            status = "Verified"
        elif document and document.status.casefold() == "rejected":
            status = "Rejected"
        elif document:
            status = "Received"
        else:
            status = "Missing"
        required_documents.append(
            {
                "doc_type": doc_type,
                "status": status,
                "document_id": document.id if document else None,
            }
        )

    missing_documents = [
        item["doc_type"]
        for item in required_documents
        if item["status"] != "Verified"
    ]
    return {
        "direction": direction,
        "ready": not missing_documents,
        "required_documents": required_documents,
        "missing_documents": missing_documents,
    }


def customs_duties_match(clearance: CustomsClearance | None) -> bool:
    if (
        clearance is None
        or not clearance.duty_line_items
        or clearance.duty_amount is None
    ):
        return False
    estimated = sum(
        (Decimal(str(item.total_duty)) for item in clearance.duty_line_items),
        start=Decimal("0.00"),
    )
    challan = Decimal(str(clearance.duty_amount))
    return abs(estimated - challan) <= Decimal("0.01")


def customs_are_cleared(
    clearance: CustomsClearance | None,
    documents: list[ShipmentDocument],
) -> bool:
    if clearance is None:
        return False
    checklist = build_document_checklist(clearance.filing_type, documents)
    if not checklist["ready"] or not customs_duties_match(clearance):
        return False

    status = clearance.status.casefold()
    duty_is_paid = (
        clearance.duty_amount is None
        or clearance.duty_amount <= 0
        or clearance.duty_paid_at is not None
        or status in {"duty paid", "out of charge"}
    )
    return duty_is_paid and (
        clearance.out_of_charge_at is not None or status == "out of charge"
    )
