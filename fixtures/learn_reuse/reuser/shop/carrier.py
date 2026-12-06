"""Outbound calls to ShipFast, the shop's parcel carrier."""


class CarrierClient:
    """Thin wrapper over the HTTP transport used for ShipFast."""

    def __init__(self, transport):
        self.transport = transport

    def post(self, path: str, payload: dict, headers: dict | None = None) -> dict:
        """POST a JSON payload to ShipFast and return the decoded response."""
        return self.transport.send("POST", path, payload, headers or {})
