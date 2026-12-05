import time


def retry(times: int, backoff: float):
    """Decorator: retry on ConnectionError up to `times` attempts with linear backoff."""
    def wrap(fn):
        def inner(*a, **kw):
            for attempt in range(times):
                try:
                    return fn(*a, **kw)
                except ConnectionError:
                    if attempt == times - 1:
                        raise
                    time.sleep(backoff * (attempt + 1))
        inner.__wrapped__ = fn
        inner.retry_times = times
        return inner
    return wrap
