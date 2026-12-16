# Module 07: Descriptors & Metaclasses — Python's Unique Object Model

## Overview
This module explores two features with **no C# equivalent**: descriptors and metaclasses. They power Python's property system, `@classmethod`, `@staticmethod`, Django ORM, SQLAlchemy, and more. You'll build a mini-ORM that auto-generates `__init__`, validates fields, and returns typed `QuerySet` objects.

## Key Concepts (No C# Equivalent)

### Descriptor Protocol
A descriptor is an object that defines `__get__`, `__set__`, and/or `__delete__` methods. When a descriptor is a class attribute, Python intercepts attribute access on instances and delegates to these methods.

```python
class Field:
    """Descriptor that validates and stores a typed value."""

    def __init__(self, type_: type, default: Any = None):
        self.type_ = type_
        self.default = default
        self._name = ""  # set by __set_name__

    def __get__(self, obj: object | None, objtype: type | None = None) -> Any:
        if obj is None:
            return self  # class-level access returns the descriptor itself
        return obj.__dict__.get(self._name, self.default)

    def __set__(self, obj: object, value: Any) -> None:
        if not isinstance(value, self.type_):
            raise TypeError(f"Expected {self.type_.__name__}, got {type(value).__name__}")
        obj.__dict__[self._name] = value
```

This is how `@property` works under the hood — `property` is a descriptor class.

```python
# @property is syntactic sugar for a descriptor
class C:
    @property
    def x(self) -> int:
        return self._x

    @x.setter
    def x(self, value: int) -> None:
        self._x = value

# Equivalent to:
class C:
    def __get_x(self) -> int: ...
    def __set_x(self, value: int) -> None: ...
    x = property(__get_x, __set_x)
```

### Metaclasses: `class Meta(type)`
A metaclass is the **class of a class**. Just as a class defines how instances behave, a metaclass defines how classes behave. When you define `class Meta(type):`, you're creating a metaclass.

```python
class Meta(type):
    def __new__(mcs, name: str, bases: tuple[type, ...], namespace: dict[str, Any]) -> type:
        # Called when a new class is created
        # mcs: the metaclass (Meta)
        # name: the class name (e.g., "User")
        # bases: base classes (e.g., (Model,))
        # namespace: class dict (attributes, methods)
        cls = super().__new__(mcs, name, bases, namespace)
        # Customize cls here (e.g., auto-generate __init__)
        return cls

class Model(metaclass=Meta):
    """All model classes will use Meta as their metaclass."""
    pass

class User(Model):
    # When this line executes, Meta.__new__ is called
    name: str = Field(str)
    age: int = Field(int)
```

| C# | Python |
|----|--------|
| — | Descriptors: intercept attribute access on instances |
| — | `@property`: descriptor for computed attributes |
| — | Metaclasses: customize class creation |
| — | `__init_subclass__`: lighter alternative to metaclasses |
| `class Repo<T>` | `class Repo[T]:` (type parameter syntax, Python 3.12) |
| Attributes defined as auto-properties | Fields declared as class-level descriptor instances |

### Python 3.12 and later: generics and `__set_name__`

Python calls `__set_name__(self, owner, name)` on each descriptor when it creates the class. The descriptor then learns its attribute name. A metaclass does not need to set the name. The solution of this module uses `__set_name__`.

The `QuerySet` class in the solution uses the generic class syntax of PEP 695:

```python
class QuerySet[T]:
    def filter(self, **kwargs: Any) -> QuerySet[T]: ...
```

This syntax needs Python 3.12. Before Python 3.12, write `class QuerySet(Generic[T])` and define `T = TypeVar("T")`. The name `QuerySet[T]` in the return annotation is a forward reference. It needs `from __future__ import annotations` on Python 3.13 and older. Python 3.14 and later evaluate annotations only when needed, so the import is not required there.

## Project: Mini-ORM

Build a lightweight ORM with:
1. A `Field` descriptor that validates types
2. A `ModelMeta` metaclass that auto-generates `__init__` from fields
3. A `QuerySet` class with method chaining (`.filter()`, `.order_by()`)
4. An in-memory `Database` table

### Exercises
1. ✅ Create `Field` descriptor with `__get__` / `__set__` that validates type
2. ✅ Create `ModelMeta` metaclass that collects fields and generates `__init__`
3. ✅ Create base `Model` class using `ModelMeta`
4. ✅ Create `QuerySet` with lazy `.filter()` and `.order_by()` (method chaining)
5. ✅ Create `Table` — an in-memory collection of models
6. (Bonus) Add `.first()`, `.count()`, `.delete()` to QuerySet
7. (Bonus) Add `ForeignKey` descriptor that references another model

## Sources

- https://docs.python.org/3/whatsnew/3.12.html — Type parameter syntax and the `type` statement (PEP 695) (checked 2026-12-16)
- https://docs.python.org/3/whatsnew/3.14.html — Deferred evaluation of annotations (PEP 649, PEP 749) (checked 2026-12-16)
- https://docs.python.org/3/library/__future__.html — `from __future__ import annotations` is optional and will be deprecated and removed later (checked 2026-12-16)
- https://docs.python.org/3/howto/descriptor.html — `type` calls `__set_name__(owner, name)` on each descriptor when a new class is created (checked 2026-12-16)
