from datetime import datetime, timezone

from shop.discounts import happy_hour_price


def test_happy_hour(frozen_clock):
    frozen_clock.set(datetime(2026, 1, 1, 17, 30, tzinfo=timezone.utc))
    assert happy_hour_price(1000) == 900


def test_full_price_before_midnight(frozen_clock):
    frozen_clock.set(datetime(2026, 1, 1, 23, 59, 59, tzinfo=timezone.utc))
    assert happy_hour_price(1000) == 1000
