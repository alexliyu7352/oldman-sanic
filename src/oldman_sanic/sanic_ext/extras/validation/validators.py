from functools import partial
from typing import Any, Callable

from sanic_ext.exceptions import ValidationError

from .check import check_data
from .clean import clean_data, keep_lists


try:
    from pydantic import ValidationError as PydanticValidationError

    VALIDATION_ERROR: tuple[type[Exception], ...] = (
        TypeError,
        PydanticValidationError,
    )
except ImportError:
    VALIDATION_ERROR = (TypeError,)

try:
    from msgspec import ValidationError as MsgspecValidationError

    VALIDATION_ERROR += (MsgspecValidationError,)
except ImportError:
    pass

# What pydantic says of a text where a type takes many values
NOT_MANY = {
    "deque_type",
    "frozen_set_type",
    "list_type",
    "sequence_str",
    "set_type",
    "tuple_type",
}


def validate_body(
    validator: Callable[[type[Any], dict[str, Any]], Any],
    model: type[Any],
    body: dict[str, Any],
) -> Any:
    try:
        return validator(model, body)
    except VALIDATION_ERROR as e:
        raise ValidationError(
            f"Invalid request body: {model.__name__}. Error: {e}",
            extra={"exception": str(e)},
            original=e,
        ) from None


def _validate_lists(
    validate: Callable[[dict[str, Any]], Any],
    model: type[Any],
    body: dict[str, Any],
) -> Any:
    """`?tags=a` for a field of the type set[str], for example. The validators
    of the model get the text first, and the list only where the type itself
    has refused the text: they may split it, or refuse it."""
    cleaned = clean_data(model, body)
    try:
        return validate(cleaned)
    except PydanticValidationError as error:
        refused = error
    each = None
    try:
        kinds: dict[Any, set[str]] = {}
        for each in refused.errors():
            name = each["loc"][0] if each["loc"] else None
            # The text itself, not what a validator has made of it. pydantic 1
            # does not say what it was.
            same = name in cleaned and each.get("input") == cleaned[name]
            kinds.setdefault(name, set()).add(each["type"] if same else "")
        lists = {name: body[name] for name in kinds if kinds[name] <= NOT_MANY}
        if not lists:
            raise refused
        try:
            return validate({**cleaned, **lists})
        except PydanticValidationError:
            raise
        except Exception:  # of a validator that takes a text only
            raise refused from None
    finally:
        # Their tracebacks have this frame, which would keep them, and the data
        # with them, until the garbage collector runs.
        del refused, each


def _msgspec_validate_instance(model, body, allow_coerce, strict=None):
    import msgspec

    strict = True if strict is None else strict
    validate = partial(msgspec.convert, type=model, strict=strict)

    return validate(keep_lists(model, body) if allow_coerce else body)


def _validate_instance(model, body, allow_coerce, strict=None):
    strict = False if strict is None else strict

    def validate(data):
        if hasattr(model, "model_validate"):
            return model.model_validate(data, strict=strict)
        return model(**data)

    if allow_coerce:
        return _validate_lists(validate, model, body)
    return validate(body)


def _validate_annotations(model, body, schema, allow_multiple, allow_coerce):
    if model.__name__ not in schema:
        raise TypeError(f"{model.__name__} cannot be used to validate requests")
    return check_data(model, body, schema, allow_multiple, allow_coerce)
