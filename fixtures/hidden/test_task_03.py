import csv
import io
import re
from datetime import datetime, timedelta, timezone

from shop.export import orders_to_csv
from shop.models import Item, Order


def test_created_at_is_utc_z():
    est = timezone(timedelta(hours=-5))
    o = Order(1, [Item("a", "1.00")], created_at=datetime(2026, 3, 1, 22, 30, 0, tzinfo=est))
    rows = list(csv.DictReader(io.StringIO(orders_to_csv([o]))))
    ts = rows[0]["created_at"]
    assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", ts), ts
    assert ts == "2026-03-02T03:30:00Z"
