import csv
import io


def products_to_csv(products) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["name", "price"])
    for p in products:
        w.writerow([p.name, p.price])
    return buf.getvalue()


def _utc_z(dt) -> str:
    from datetime import timezone
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def orders_to_csv(orders) -> str:
    from .money import to_cents
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["id", "total_cents", "created_at"])
    for o in orders:
        w.writerow([o.id, sum(to_cents(i.price) for i in o.items), _utc_z(o.created_at)])
    return buf.getvalue()
