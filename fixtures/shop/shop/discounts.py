from . import clock


def happy_hour_price(cents: int) -> int:
    """10% off between 17:00 and 18:59 UTC, full price otherwise."""
    h = clock.now().hour
    return cents * 9 // 10 if 17 <= h < 19 else cents
