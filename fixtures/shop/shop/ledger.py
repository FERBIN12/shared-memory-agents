class Ledger:
    """Append-only money ledger. Rows are never edited or deleted."""

    def __init__(self):
        self.rows = []

    def add(self, order_id: int, amount_cents: int, kind: str = "charge") -> int:
        self.rows.append({"id": len(self.rows), "order_id": order_id, "amount_cents": amount_cents, "kind": kind})
        return len(self.rows) - 1

    def reverse(self, entry_id: int) -> int:
        """Audit-safe undo: append an opposite row that points at the original."""
        orig = self.rows[entry_id]
        rid = self.add(orig["order_id"], -orig["amount_cents"], kind="reversal")
        self.rows[rid]["reverses"] = entry_id
        return rid

    def balance(self, order_id: int) -> int:
        return sum(r["amount_cents"] for r in self.rows if r["order_id"] == order_id)
