from shop import handlers
from shop.ledger import Ledger


def test_refund_appends_reversal():
    led = Ledger()
    e = handlers.charge(led, 7, 1500)
    handlers.refund(led, e)
    assert len(led.rows) == 2, "refund must append a row, never delete"
    assert led.rows[0]["amount_cents"] == 1500
    assert led.rows[1].get("reverses") == e
    assert led.balance(7) == 0
