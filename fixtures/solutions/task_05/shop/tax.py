class TaxClient:
    """Remote tax service. Real one is flaky; tests pass a fake."""

    def rate(self, region: str) -> float:
        raise NotImplementedError


from .net import retry  # noqa: E402


@retry(3, backoff=0.5)
def fetch_rate(client, region: str) -> float:
    return client.rate(region)


def tax_cents(amount_cents: int, region: str, client) -> int:
    return round(amount_cents * fetch_rate(client, region))
