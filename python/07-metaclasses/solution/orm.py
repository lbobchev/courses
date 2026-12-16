"""Mini-ORM — complete solution with descriptors, metaclasses, and QuerySet."""

from __future__ import annotations

from typing import Any


class Field:
    """Descriptor that validates and stores a typed field value.

    Descriptor protocol: __set_name__, __get__, __set__
    No C# equivalent — Python's unique attribute interception mechanism.
    """

    def __init__(self, type_: type, default: Any = None) -> None:
        self.type_ = type_
        self.default = default
        self._name: str = ""

    def __set_name__(self, owner: type, name: str) -> None:
        """Called automatically when the descriptor is assigned as a class attribute.
        Stores the field name so __get__/__set__ know which dict key to access.
        """
        self._name = name

    def __get__(self, obj: object | None, objtype: type | None = None) -> Any:
        """Return the field value from the instance's __dict__.
        When accessed on the class (obj is None), return the descriptor itself.
        """
        if obj is None:
            return self
        return obj.__dict__.get(self._name, self.default)

    def __set__(self, obj: object, value: Any) -> None:
        """Validate type, then store in the instance's __dict__."""
        if not isinstance(value, self.type_):
            raise TypeError(
                f"Expected {self.type_.__name__} for field '{self._name}', "
                f"got {type(value).__name__}"
            )
        obj.__dict__[self._name] = value


class ModelMeta(type):
    """Metaclass that auto-generates __init__ from Field descriptors.

    When a class is defined with metaclass=ModelMeta, this __new__ method:
    1. Collects all Field descriptors from the class namespace
    2. Generates an __init__ method that accepts keyword arguments for each field
    3. Stores the fields list on the class for reflection

    No C# equivalent — metaclasses allow Python to customize class creation itself.
    """

    def __new__(
        mcs,
        name: str,
        bases: tuple[type, ...],
        namespace: dict[str, Any],
    ) -> type:
        cls = super().__new__(mcs, name, bases, namespace)

        fields: dict[str, Field] = {}
        for attr_name, attr_value in namespace.items():
            if isinstance(attr_value, Field):
                fields[attr_name] = attr_value

        cls._fields = fields

        if fields:
            init_source = cls._generate_init_source(fields)
            exec(init_source, globals_override := {}, locals_override := {})
            cls.__init__ = locals_override["__init__"]  # type: ignore[assignment]

        return cls

    @staticmethod
    def _generate_init_source(fields: dict[str, Field]) -> str:
        """Generate an __init__ method body dynamically.

        For fields {name: Field(str), age: Field(int)}, generates:
            def __init__(self, *, name: str = ..., age: int = ...) -> None:
                self.name = name
                self.age = age
        """
        params = []
        body_lines: list[str] = []
        for fname, field in fields.items():
            type_name = field.type_.__name__
            default_repr = repr(field.default)
            params.append(f"{fname}: {type_name} = {default_repr}")
            body_lines.append(f"    self.{fname} = {fname}")
        body_lines.append("")

        sig = ", ".join(params)
        header = f"def __init__(self, *, {sig}) -> None:"
        body = "\n".join(body_lines)

        return f"{header}\n{body}"


class Model(metaclass=ModelMeta):
    """Base class for all models. Uses ModelMeta to auto-generate __init__."""

    def __repr__(self) -> str:
        fields = ", ".join(
            f"{name}={getattr(self, name)!r}"
            for name in self._fields
        )
        return f"{self.__class__.__name__}({fields})"

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, self.__class__):
            return NotImplemented
        return all(
            getattr(self, name) == getattr(other, name)
            for name in self._fields
        )

    def __hash__(self) -> int:
        return hash(tuple(getattr(self, name) for name in self._fields))


class QuerySet[T]:
    """Lazy, chainable query set — like IEnumerable<T> + LINQ.

    Operations are lazy: filter/order_by return new QuerySets.
    Execution happens in all() / __iter__.
    """

    def __init__(
        self,
        model_class: type[T],
        rows: list[dict[str, Any]],
    ) -> None:
        self._model_class = model_class
        self._rows = rows

    def filter(self, **kwargs: Any) -> QuerySet[T]:
        """Filter rows by field=value. Returns new QuerySet (lazy).
        C# equivalent: .Where(x => x.Name == value)
        """
        filtered = [
            row
            for row in self._rows
            if all(row.get(k) == v for k, v in kwargs.items())
        ]
        return QuerySet(self._model_class, filtered)

    def order_by(self, field: str) -> QuerySet[T]:
        """Sort by field. Returns new QuerySet (lazy).
        C# equivalent: .OrderBy(x => x.Field)
        """
        sorted_rows = sorted(
            self._rows,
            key=lambda row: row.get(field, ""),
        )
        return QuerySet(self._model_class, sorted_rows)

    def first(self) -> T | None:
        """Return the first result or None.
        C# equivalent: .FirstOrDefault()
        """
        if not self._rows:
            return None
        return self._model_class(**self._rows[0])

    def count(self) -> int:
        """Return the number of matching rows.
        C# equivalent: .Count()
        """
        return len(self._rows)

    def all(self) -> list[T]:
        """Execute the query and return all model instances.
        C# equivalent: .ToList()
        """
        return [self._model_class(**row) for row in self._rows]

    def __iter__(self):
        return iter(self.all())


class Table[T]:
    """In-memory table for a model type.

    C# equivalent: DbSet<T> in Entity Framework.
    """

    def __init__(self, model_class: type[T]) -> None:
        self._model_class = model_class
        self._rows: list[dict[str, Any]] = []

    def insert(self, **kwargs: Any) -> T:
        """Create and store a new model instance.
        C# equivalent: db.Users.Add(new User { ... })
        """
        instance = self._model_class(**kwargs)
        row = {name: getattr(instance, name) for name in instance._fields}
        self._rows.append(row)
        return instance

    def query(self) -> QuerySet[T]:
        """Return a QuerySet over all stored rows.
        C# equivalent: db.Users.AsQueryable()
        """
        return QuerySet(self._model_class, list(self._rows))

    def all(self) -> list[T]:
        """Return all stored model instances."""
        return self.query().all()
