from shop.money import fmt, to_cents


def test_to_cents():
    assert to_cents("0.10") == 10
    assert to_cents("19.99") == 1999


def test_fmt():
    assert fmt(1999) == "$19.99"
