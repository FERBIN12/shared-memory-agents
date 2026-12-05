from .catalog import Catalog


def search(catalog: Catalog, query: str):
    q = query.lower()
    return [p for p in catalog.scan() if q in p.name.lower()]
