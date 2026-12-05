from . import config


def shipping_cents(order_total_cents: int) -> int:
    return 0 if config.flag("free_shipping") else 599
