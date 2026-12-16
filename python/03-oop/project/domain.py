"""E-commerce Domain Model — TODO: complete all sections.

Build the domain model for an e-commerce system.
"""

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum, auto
from typing import Protocol


# TODO: Add @dataclass(slots=True) to define __slots__ and the dataclass methods
# TODO: Validate unit_price > 0 in __post_init__
class Product:
    sku: str
    name: str
    unit_price: Decimal


# TODO: Add @dataclass
class Customer:
    customer_id: str
    name: str
    email: str
    loyalty_points: int = 0


@dataclass
class LineItem:
    """A single line in an order."""

    # TODO: add product: Product and quantity: int fields
    # TODO: validate quantity > 0 in __post_init__
    ...


class OrderStatus(Enum):
    PENDING = auto()
    PAID = auto()
    SHIPPED = auto()
    DELIVERED = auto()
    CANCELLED = auto()


# TODO: Complete the Order class
# TODO: Add @dataclass
# TODO: Add a total property that sums line item totals
# TODO: Add a @classmethod create(...) factory
class Order:
    ...


# TODO: Define a Discountable Protocol with a method apply_discount(self, percentage: Decimal) -> None
class Discountable(Protocol):
    ...


# TODO: Implement Discountable on Order (subtract % from each line item)
