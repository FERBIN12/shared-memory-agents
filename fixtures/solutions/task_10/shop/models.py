import warnings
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
    def __init__(self, id: int, full_name: str):
        self.id = id
        self.full_name = full_name

    @property
    def name(self) -> str:
        warnings.warn("Customer.name is deprecated, use full_name", DeprecationWarning, stacklevel=2)
        return self.full_name

    @name.setter
    def name(self, value: str) -> None:
        warnings.warn("Customer.name is deprecated, use full_name", DeprecationWarning, stacklevel=2)
        self.full_name = value

    def to_dict(self) -> dict:
        return {"id": self.id, "full_name": self.full_name, "name": self.full_name}
