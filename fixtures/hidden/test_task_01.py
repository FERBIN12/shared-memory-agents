from shop.models import Item, Order


def test_total_is_int_cents():
    o = Order(1, [Item("gum", "0.10")] * 3)
    assert isinstance(o.total, int)
    assert o.total == 30


def test_total_rounding():
    assert Order(2, [Item("a", "19.99"), Item("b", "0.01")]).total == 2000
