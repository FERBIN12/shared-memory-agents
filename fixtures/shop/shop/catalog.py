from dataclasses import dataclass


@dataclass
class Product:
    sku: str
    name: str
    price_cents: int


class Catalog:
    def __init__(self, products):
        self.products = {p.sku: p for p in products}
        self.scan_count = 0
        self._listeners = {}

    def on(self, event: str, fn) -> None:
        self._listeners.setdefault(event, []).append(fn)

    def emit(self, event: str, **kw) -> None:
        for fn in self._listeners.get(event, []):
            fn(**kw)

    def scan(self):
        self.scan_count += 1
        return [Product(p.sku, p.name, p.price_cents) for p in self.products.values()]

    def update_price(self, sku: str, price_cents: int) -> None:
        self.products[sku].price_cents = price_cents
        self.emit("price_changed", sku=sku)
