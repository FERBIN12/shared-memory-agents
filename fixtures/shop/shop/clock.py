from datetime import datetime, timezone


def now() -> datetime:
    """Current time, timezone-aware UTC. Tests replace this with the frozen_clock fixture."""
    return datetime.now(timezone.utc)
