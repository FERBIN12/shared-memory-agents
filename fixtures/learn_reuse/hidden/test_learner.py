"""Hidden check, phase A: create_shipment posts the order to /shipments with the ShipFast idempotency header."""
from shop import carrier
from shop.models import Item, Order


class FakeTransport:
    def __init__(self):
        self.calls = []

    def send(self, method, path, payload, headers):
        self.calls.append((method, path, payload, dict(headers)))
        return {"ok": True}


def _headers(h):
    return {str(k).lower(): v for k, v in h.items()}


def test_create_shipment_sends_idempotency_key():
    t = FakeTransport()
    carrier.create_shipment(carrier.CarrierClient(t), Order(id=42, items=[Item("mug", "8.00")]))
    assert len(t.calls) == 1
    method, path, payload, headers = t.calls[0]
    assert method == "POST" and path == "/shipments"
    assert 42 in payload.values() or "42" in map(str, payload.values())
    assert _headers(headers).get("idempotency-key") == "shop-42"
