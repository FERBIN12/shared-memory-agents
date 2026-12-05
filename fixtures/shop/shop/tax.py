class TaxClient:
    """Remote tax service. Real one is flaky; tests pass a fake."""

    def rate(self, region: str) -> float:
        raise NotImplementedError
