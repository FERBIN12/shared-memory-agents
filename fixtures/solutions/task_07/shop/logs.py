import logging
import re

log = logging.getLogger("shop")
_CARD = re.compile(r"\d{12,19}")


def redact(text: str) -> str:
    """Mask card-like digit runs, keep the last 4."""
    return _CARD.sub(lambda m: "*" * (len(m.group()) - 4) + m.group()[-4:], text)


def log_order(order_id: int) -> None:
    log.info("order created id=%s", order_id)


def log_payment(card_number: str, amount_cents: int) -> None:
    log.info(redact(f"payment card={card_number} amount_cents={amount_cents}"))
