from dataclasses import dataclass, field
from decimal import Decimal


@dataclass(frozen=True)
class Item:
    sku: str
    price: Decimal
    quantity: int = 1


@dataclass
class Cart:
    items: list[Item] = field(default_factory=list)

    def add(self, item: Item) -> None:
        if item.quantity < 1:
            raise ValueError("quantity must be at least 1")
        self.items.append(item)

    def total(self) -> Decimal:
        return sum((i.price * i.quantity for i in self.items), Decimal("0"))
