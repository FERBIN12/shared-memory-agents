import pytest

from shop import tax


class Flaky:
    def __init__(self):
        self.calls = 0

    def rate(self, region):
        self.calls += 1
        if self.calls < 3:
            raise ConnectionError("timeout")
        return 0.07


def test_tax_retries(monkeypatch):
    monkeypatch.setattr("time.sleep", lambda s: None)
    c = Flaky()
    assert tax.tax_cents(1000, "MA", c) == 70
    assert c.calls == 3


def test_tax_uses_shared_retry():
    assert getattr(tax.fetch_rate, "retry_times", None) == 3, "use net.retry(3, backoff=0.5)"
