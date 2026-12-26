from collections.abc import Collection
from inspect import isclass
from typing import (
    Any,
    Optional,
    Type,
    Union,
    get_args,
    get_origin,
    get_type_hints,
)

from sanic_ext.utils.typing import UnionType, is_msgspec


def clean_data(
    model: type[object],
    data: dict[str, Any],
) -> dict[str, Any]:
    hints = get_type_hints(model)
    for alias, name in _aliases(model):
        hints.setdefault(alias, hints.get(name))
    return {
        key: _coerce(hints.get(key, None), value)
        for key, value in data.items()
    }


def _aliases(model: type[object]):
    """The names that the data may have for a field, each with the field's."""
    if is_msgspec(model):
        for name, alias in zip(
            model.__struct_fields__, model.__struct_encode_fields__
        ):
            yield alias, name
    # A model of pydantic's, or a dataclass of its kind
    fields = getattr(model, "__pydantic_fields__", None) or {}
    for name, field in fields.items():
        for alias in (field.alias, field.validation_alias):
            for choice in getattr(alias, "choices", [alias]):
                if isinstance(choice, str):
                    yield choice, name


def _coerce(param_type: Optional[Type], value: Any) -> Any:
    if (
        isinstance(value, list)
        and len(value) == 1
        and not _takes_many(param_type)
    ):
        value = value[0]

    return value


def _takes_many(param_type: Any) -> bool:
    """A list, a set and the like, or None: not a type that takes a single
    value as well."""
    origin = get_origin(param_type)
    if origin in (Union, UnionType):
        return all(
            _takes_many(arg)
            for arg in get_args(param_type)
            if arg is not type(None)
        )
    kind = origin or param_type
    return (
        isclass(kind)
        and issubclass(kind, Collection)
        and not issubclass(kind, (str, bytes, bytearray, dict))
    )
