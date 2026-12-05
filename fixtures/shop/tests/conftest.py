from datetime import datetime, timezone

import pytest

from shop import clock


@pytest.fixture
def frozen_clock(monkeypatch):
    """Freeze shop.clock.now. Use set(...) to move it."""
    class Frozen:
        t = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)

        def set(self, t):
            self.t = t

    f = Frozen()
    monkeypatch.setattr(clock, "now", lambda: f.t)
    return f
