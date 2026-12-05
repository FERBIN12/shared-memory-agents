from dataclasses import dataclass, field
from datetime import datetime

from . import clock


@dataclass
class Item:
    name: str
    price: str  # dollar string as it comes from the catalog feed, e.g. "0.10"


@dataclass
class Order:
    id: int
    items: list = field(default_factory=list)
    created_at: datetime = field(default_factory=clock.now)


class Customer:
    def __init__(self, id: int, name: str):
        self.id = id
        self.name = name

    def to_dict(self) -> dict:
        return {"id": self.id, "name": self.name}
