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
        ) from None


def _validate_lists(
    validate: Callable[[dict[str, Any]], Any],
    model: type[Any],
    body: dict[str, Any],
) -> Any:
    cleaned = clean_data(model, body)
    try:
        return validate(cleaned)
    except Exception:
        lists = keep_lists(model, body)
        if lists == cleaned:
            raise
    return validate(lists)


def _msgspec_validate_instance(model, body, allow_coerce, strict=None):
    import msgspec

    strict = True if strict is None else strict
    validate = partial(msgspec.convert, type=model, strict=strict)

    try:
        if allow_coerce:
            return _validate_lists(validate, model, body)
        return validate(body)
    except msgspec.ValidationError as e:
        # Convert msgspec.ValidationError into TypeError for consistent
        # behaviour with _validate_instance
        raise TypeError(str(e))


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
