from decimal import Decimal, ROUND_HALF_UP

from app.models.customs import CustomsTariffRate


CENT = Decimal("0.01")
HUNDRED = Decimal("100")


def _money(amount: Decimal) -> Decimal:
    return amount.quantize(CENT, rounding=ROUND_HALF_UP)


def calculate_customs_duty(
    assessable_value: Decimal,
    tariff: CustomsTariffRate,
) -> dict[str, Decimal]:
    value = _money(assessable_value)
    bcd = _money(value * Decimal(str(tariff.bcd_rate_percent)) / HUNDRED)
    cess = _money(value * Decimal(str(tariff.cess_rate_percent)) / HUNDRED)
    gst = _money(
        (value + bcd + cess)
        * Decimal(str(tariff.gst_rate_percent))
        / HUNDRED
    )
    return {
        "assessable_value": value,
        "bcd_amount": bcd,
        "gst_amount": gst,
        "cess_amount": cess,
        "total_duty": bcd + gst + cess,
    }
