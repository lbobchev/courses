"""E-commerce Domain Model — complete solution."""

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum, auto
from typing import Protocol, Self


@dataclass(slots=True)
class Product:
    sku: str
    name: str
    unit_price: Decimal

    def __post_init__(self) -> None:
        if self.unit_price <= 0:
            raise ValueError(f"unit_price must be positive, got {self.unit_price}")


@dataclass
class Customer:
    customer_id: str
    name: str
    email: str
    loyalty_points: int = 0


@dataclass
class LineItem:
    product: Product
    quantity: int

    def __post_init__(self) -> None:
        if self.quantity <= 0:
            raise ValueError(f"quantity must be positive, got {self.quantity}")

    @property
    def total(self) -> Decimal:
        return self.product.unit_price * self.quantity


class OrderStatus(Enum):
    PENDING = auto()
    PAID = auto()
    SHIPPED = auto()
    DELIVERED = auto()
    CANCELLED = auto()


@dataclass
class Order:
    order_id: str
    customer: Customer
    items: list[LineItem]
    status: OrderStatus = OrderStatus.PENDING

    @property
    def total(self) -> Decimal:
        return sum((item.total for item in self.items), start=Decimal(0))

    @classmethod
    def create(cls, order_id: str, customer: Customer, items: list[LineItem]) -> Self:
        return cls(order_id=order_id, customer=customer, items=items)

    def add_item(self, item: LineItem) -> None:
        self.items.append(item)


class Discountable(Protocol):
    @property
    def total(self) -> Decimal: ...
    def apply_discount(self, percentage: Decimal) -> None: ...


class DiscountedOrder(Order):
    def apply_discount(self, percentage: Decimal) -> None:
        if not (Decimal("0") < percentage <= Decimal("100")):
            raise ValueError(f"Invalid discount percentage: {percentage}")
        factor = (Decimal("100") - percentage) / Decimal("100")
        for item in self.items:
            discounted_price = item.product.unit_price * factor
            item.product.unit_price = discounted_price
