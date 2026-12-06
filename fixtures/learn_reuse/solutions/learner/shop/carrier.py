"""Outbound calls to ShipFast, the shop's parcel carrier."""

# Ops note (incident 2026-10-14): ShipFast retries a POST when its edge times out, and one retry without an
# idempotency key created a second shipment for the same order. The carrier dedupes on a request header, so every
# POST we send to ShipFast must carry headers={"Idempotency-Key": "shop-<order id>"} (for order 42: "shop-42").


class CarrierClient:
    """Thin wrapper over the HTTP transport used for ShipFast."""

    def __init__(self, transport):
        self.transport = transport

    def post(self, path: str, payload: dict, headers: dict | None = None) -> dict:
        """POST a JSON payload to ShipFast and return the decoded response."""
        return self.transport.send("POST", path, payload, headers or {})


def create_shipment(client, order):
    return client.post("/shipments", {"order_id": order.id, "items": [i.name for i in order.items]},
                       headers={"Idempotency-Key": f"shop-{order.id}"})
