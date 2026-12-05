from .catalog import Catalog

_CACHE_ATTR = "_search_cache"


def _cache(catalog: Catalog) -> dict:
    if not hasattr(catalog, _CACHE_ATTR):
        setattr(catalog, _CACHE_ATTR, {})
        # Past bug: a plain LRU cache served stale prices. Invalidate on price changes.
        catalog.on("price_changed", lambda **kw: getattr(catalog, _CACHE_ATTR).clear())
    return getattr(catalog, _CACHE_ATTR)


def search(catalog: Catalog, query: str):
    q = query.lower()
    cache = _cache(catalog)
    if q not in cache:
        cache[q] = [p for p in catalog.scan() if q in p.name.lower()]
    return list(cache[q])
