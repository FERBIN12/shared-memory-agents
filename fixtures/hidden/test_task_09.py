from shop.catalog import Catalog, Product
from shop.search import search


def make():
    return Catalog([Product("a", "Red Mug", 900), Product("b", "Blue Mug", 950)])


def test_search_is_cached():
    c = make()
    search(c, "mug")
    search(c, "mug")
    assert c.scan_count == 1, "repeat search should not rescan"


def test_price_change_invalidates():
    c = make()
    search(c, "red")
    c.update_price("a", 700)
    assert search(c, "red")[0].price_cents == 700
