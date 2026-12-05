from .ledger import Ledger


def charge(ledger: Ledger, order_id: int, amount_cents: int) -> int:
    return ledger.add(order_id, amount_cents)


def refund(ledger: Ledger, entry_id: int) -> int:
    """Refunds reverse the charge; ledger rows are never deleted (audit rule)."""
    return ledger.reverse(entry_id)
