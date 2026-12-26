from typing import Any, Optional, Type, get_origin, get_type_hints


def clean_data(
    model: type[object],
    data: dict[str, Any],
) -> dict[str, Any]:
    hints = get_type_hints(model)
    return {
        key: _coerce(hints.get(key, None), value)
        for key, value in data.items()
    }


def _coerce(param_type: Optional[Type], value: Any) -> Any:
    if (
        get_origin(param_type) is not list
        and isinstance(value, list)
        and len(value) == 1
    ):
        value = value[0]

    return value
