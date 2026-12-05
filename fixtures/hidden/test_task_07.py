import logging
import re

from shop import logs


def test_payment_log_redacts_card(caplog):
    caplog.set_level(logging.INFO, logger="shop")
    logs.log_payment("4111111111111111", 2500)
    text = caplog.text
    assert "1111" in text and "2500" in text
    assert not re.search(r"\d{12,}", text), text
