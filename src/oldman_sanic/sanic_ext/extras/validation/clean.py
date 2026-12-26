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

from sanic_ext.utils.typing import UnionType


def clean_data(
    model: type[object],
    data: dict[str, Any],
) -> dict[str, Any]:
    """A query or a form has a list for each name. A list of one value is
    given to the model as this value, except for a field of the type list[...].
    A validator can count on that, for example one that splits a text."""
    hints = get_type_hints(model)
    return {
        key: _coerce(hints.get(key, None), value)
        for key, value in data.items()
    }


def keep_lists(
    model: type[object],
    data: dict[str, Any],
) -> dict[str, Any]:
    """The same for a model of msgspec, with the lists of all fields that take
    many values: its types never accept a single one, and no validator is
    called before. Only the text "null" stands for None there."""
    hints = get_type_hints(model)
    for name, alias in zip(
        model.__struct_fields__, model.__struct_encode_fields__
    ):
        hints.setdefault(alias, hints.get(name))
    return {
        key: value
        if _takes_many(hint := hints.get(key)) and not _is_null(hint, value)
        else _coerce(None, value)
        for key, value in data.items()
    }


def _is_null(hint: Any, value: Any) -> bool:
    return (
        type(None) in get_args(hint)
        and isinstance(value, list)
        and len(value) == 1
        and str(value[0]).lower() == "null"
    )


def _coerce(param_type: Optional[Type], value: Any) -> Any:
    if (
        get_origin(param_type) is not list
        and isinstance(value, list)
        and len(value) == 1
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
