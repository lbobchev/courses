# Module 03: Python OOP — Dataclasses, Properties, Protocols

## Overview
Build an e-commerce domain model (Product, Customer, Order, LineItem) using Python's object-oriented features. Python has no `interface` keyword, no `record` keyword, and no access modifiers — but it provides powerful alternatives.

## Key Concepts

### `@dataclass` vs `record`

```python
from dataclasses import dataclass

@dataclass
class Point:
    x: int
    y: int

p = Point(1, 2)
print(p)          # Point(x=1, y=2)
print(p == Point(1, 2))  # True
```

```csharp
record Point(int X, int Y);
var p = new Point(1, 2);
Console.WriteLine(p);         // Point { X = 1, Y = 2 }
Console.WriteLine(p == new Point(1, 2));  // True
```

| Feature | C# `record` | Python `@dataclass` |
|---|---|---|
| Immutable by default | `record` (positional) | `frozen=True` kwarg |
| Value equality | Auto-generated | Auto-generated |
| `ToString()` | Auto-generated (`{ get; init; }`) | `__repr__` auto-generated |
| Deconstruct | Auto-generated (`var (x, y) = p`) | Manual via `__iter__` |

Two parameters make a dataclass closer to a record and smaller in memory:

```python
@dataclass(frozen=True, slots=True, kw_only=True)
class Point:
    x: int
    y: int

p = Point(x=1, y=2)    # kw_only: arguments need names
# p.x = 5              # FrozenInstanceError
```

`slots` and `kw_only` need Python 3.10. Python 3.15 adds a built-in `frozendict` (PEP 814). It is an immutable mapping that is hashable if all keys and values are hashable. It is not a subclass of `dict`.

### `@property` vs C# Properties

```python
class Circle:
    def __init__(self, radius: float) -> None:
        self._radius = radius

    @property
    def radius(self) -> float:
        return self._radius

    @radius.setter
    def radius(self, value: float) -> None:
        if value <= 0:
            raise ValueError("Radius must be positive")
        self._radius = value

    @property
    def area(self) -> float:  # read-only computed property
        return 3.14159 * self._radius ** 2
```

```csharp
class Circle
{
    private double _radius;

    public double Radius
    {
        get => _radius;
        set => _radius = value > 0 ? value : throw new ArgumentException();
    }

    public double Area => Math.PI * _radius * _radius;
}
```

### `Protocol` for Structural Subtyping

Python's `Protocol` (PEP 544) provides **structural typing** — if an object has the right methods, it satisfies the protocol. No explicit `implements` declaration needed.

```python
from typing import Protocol

class Shippable(Protocol):
    weight_kg: float
    def calculate_shipping(self) -> float: ...

def ship(item: Shippable) -> None:
    cost = item.calculate_shipping()
    print(f"Shipping ${cost:.2f} for {item.weight_kg}kg item")
```

This is more flexible than C# interfaces — you can define protocols that existing third-party types satisfy without modification.

### `ABC` + `@abstractmethod` vs Abstract Classes

```python
from abc import ABC, abstractmethod

class PaymentMethod(ABC):
    @abstractmethod
    def charge(self, amount: float) -> bool: ...

class CreditCard(PaymentMethod):
    def charge(self, amount: float) -> bool:
        print(f"Charging ${amount} to card")
        return True

# pm = PaymentMethod()  # ❌ TypeError — can't instantiate ABC
```

```csharp
abstract class PaymentMethod
{
    public abstract bool Charge(decimal amount);
}

class CreditCard : PaymentMethod
{
    public override bool Charge(decimal amount) { ... }
}
```

### `__slots__` for Memory Optimization

```python
class Point:
    __slots__ = ("x", "y")  # no __dict__ — saves ~40% memory
    def __init__(self, x: int, y: int) -> None:
        self.x = x
        self.y = y
```

For a dataclass, do not write `__slots__` by hand. Use `@dataclass(slots=True)`. The decorator creates the class with `__slots__` for you.

Each Python object normally has a `__dict__` for dynamic attributes. `__slots__` replaces it with a fixed-size tuple of descriptors — ideal for millions of small objects.

### `@classmethod` and `@staticmethod`

```python
class Order:
    tax_rate: float = 0.08  # class variable

    @classmethod
    def from_cart(cls, cart_lines: list[LineItem]) -> Self:
        """Alternative constructor — like a named factory method."""
        return cls(items=cart_lines)

    @staticmethod
    def calculate_tax(subtotal: float) -> float:
        """Pure utility — no self or cls."""
        return subtotal * Order.tax_rate
```

- `@classmethod` receives `cls` instead of `self` — used for factory methods
- Annotate a factory with `Self` (`from typing import Self`, Python 3.11) so that a subclass gets its own type back. The `Order.create` method in the solution does this.
- Mark a method that replaces a base-class method with `@override` (Python 3.12). A type checker then reports a wrong name.
- A class name in an annotation inside the class body (`list[LineItem]` or `Order`) needs no quotes in Python 3.14 and later. On Python 3.13 use quotes or `Self`.
- `@staticmethod` receives nothing — plain function namespaced in a class

### Composition over Inheritance

Python favors composition. Instead of deep inheritance hierarchies, build classes from reusable components:

```python
@dataclass
class Address:
    street: str
    city: str
    zip_code: str

@dataclass
class Customer:
    name: str
    email: str
    shipping_address: Address  # composition
    billing_address: Address   # composition
```

## Project: E-commerce Domain Model

Build the domain model for an e-commerce system with:
- `Product` — sku, name, unit_price
- `Customer` — id, name, email, loyalty_points
- `LineItem` — product, quantity
- `Order` — id, customer, items, status, total (computed)

### Requirements
1. Use `@dataclass` for all entities
2. Use `@property` for computed fields (`total`)
3. Use a `Protocol` for `Discountable` (items that can have discounts)
4. Use `@classmethod` for `Order.create(...)` factory
5. Use `slots=True` (or `__slots__`) on at least one class

### Exercises
1. Add a `LoyaltyDiscount` protocol and implement percentage-off
2. Add `@property` validation on `unit_price` (must be > 0)
3. Implement `__post_init__` to validate line item quantities
4. Add a `ShippingLabel` protocol and implement for `Address`
5. Compare memory usage with/without `__slots__` using `pympler` or `tracemalloc` (standard library)

## Sources

- https://docs.python.org/3/library/dataclasses.html — `slots=True` and `kw_only=True` were added in Python 3.10 (checked 2026-12-16)
- https://docs.python.org/3/library/typing.html — `Self` was added in Python 3.11 (checked 2026-12-16)
- https://docs.python.org/3/whatsnew/3.12.html — `@typing.override` (PEP 698) (checked 2026-12-16)
- https://docs.python.org/3/whatsnew/3.14.html — Deferred evaluation of annotations (PEP 649, PEP 749): forward references need no quotes (checked 2026-12-16)
- https://docs.python.org/3/whatsnew/3.15.html — `frozendict` built-in (PEP 814): immutable, hashable if keys and values are hashable, not a `dict` subclass (checked 2026-12-16)
