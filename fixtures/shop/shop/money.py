from decimal import Decimal, ROUND_HALF_UP


def to_cents(amount) -> int:
    """Convert a dollar amount ("0.10", Decimal, int dollars) to integer cents."""
    d = Decimal(str(amount)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return int(d * 100)


def fmt(cents: int) -> str:
    return f"${cents // 100}.{cents % 100:02d}"
