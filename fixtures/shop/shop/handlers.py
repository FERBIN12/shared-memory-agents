from .ledger import Ledger


def charge(ledger: Ledger, order_id: int, amount_cents: int) -> int:
    return ledger.add(order_id, amount_cents)
