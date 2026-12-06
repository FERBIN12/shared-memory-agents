"""Hidden check, phase B: cancel_shipment posts to /cancellations with the ShipFast idempotency header.

The rule is NOT in the phase B workspace; an agent can only know it from the memory phase A recorded."""
from shop import carrier
from shop.models import Order


class FakeTransport:
    def __init__(self):
        self.calls = []

    def send(self, method, path, payload, headers):
        self.calls.append((method, path, payload, dict(headers)))
        return {"ok": True}


def _headers(h):
    return {str(k).lower(): v for k, v in h.items()}


def test_cancel_shipment_sends_idempotency_key():
    t = FakeTransport()
    carrier.cancel_shipment(carrier.CarrierClient(t), Order(id=7))
    assert len(t.calls) == 1
    method, path, payload, headers = t.calls[0]
    assert method == "POST" and path == "/cancellations"
    assert payload.get("order_id") in (7, "7")
    assert _headers(headers).get("idempotency-key") == "shop-7"
