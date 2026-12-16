"""Mini-ORM — Descriptors, Metaclasses, and QuerySet.

Build a lightweight ORM with:
  - Field descriptor (type validation)
  - ModelMeta metaclass (auto-generates __init__)
  - Model base class
  - QuerySet with method chaining
  - Table (in-memory storage)
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any


# TODO: Implement Field descriptor
# C# equivalent: there is none — this is Python-specific.
# Descriptors intercept attribute access via __get__/__set__.
#
# class Field:
#     def __init__(self, type_: type, default: Any = None):
#         ...
#
#     def __set_name__(self, owner: type, name: str) -> None:
#         """Called when the descriptor is assigned as a class attribute."""
#         ...
#
#     def __get__(self, obj: object | None, objtype: type | None = None) -> Any:
#         """Return the field value from obj.__dict__."""
#         ...
#
#     def __set__(self, obj: object, value: Any) -> None:
#         """Validate type and store in obj.__dict__."""
#         ...
class Field:
    ...


# TODO: Implement ModelMeta metaclass
# Metaclasses are called when a class is defined (not when instantiated).
# Collect all Field instances from the class namespace and auto-generate __init__.
#
# class ModelMeta(type):
#     def __new__(mcs, name: str, bases: tuple[type, ...], namespace: dict[str, Any]) -> type:
#         # 1. Collect fields: iterate namespace, find Field instances
#         # 2. Auto-generate __init__ that accepts keyword args for each field
#         # 3. Add fields as a class attribute for reflection
#         ...
class ModelMeta(type):
    ...


# TODO: Implement Model base class using ModelMeta
# class Model(metaclass=ModelMeta):
#     ...
class Model(metaclass=ModelMeta):
    ...


# TODO: Implement QuerySet with lazy evaluation and method chaining
# C# equivalent: IEnumerable<T> with LINQ (Where, OrderBy)
#
# class QuerySet[T]:
#     def __init__(self, model_class: type[T], rows: list[dict[str, Any]]) -> None:
#         ...
#
#     def filter(self, **kwargs: Any) -> QuerySet[T]:
#         """Filter rows by field=value pairs. Returns a new QuerySet (lazy/chained)."""
#         ...
#
#     def order_by(self, field: str) -> QuerySet[T]:
#         """Sort by field. Returns a new QuerySet."""
#         ...
#
#     def all(self) -> list[T]:
#         """Execute the query and return model instances."""
#         ...
class QuerySet:
    ...


# TODO: Implement Table — an in-memory collection of models
# class Table[T]:
#     def __init__(self, model_class: type[T]) -> None:
#         ...
#
#     def insert(self, **kwargs: Any) -> T:
#         """Create a new model instance and store it."""
#         ...
#
#     def query(self) -> QuerySet[T]:
#         """Return a QuerySet over all rows."""
#         ...
class Table:
    ...
