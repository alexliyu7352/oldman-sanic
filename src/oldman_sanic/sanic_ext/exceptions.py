from sanic.exceptions import SanicException


class ValidationError(SanicException):
    """The data of a request do not fit the model of `validate`. `original` is
    what the library of the model raised: a ValidationError of pydantic or
    msgspec, say. It is None if a function in place of a model raised this."""

    status_code = 400

    def __init__(self, *args, original: Exception | None = None, **kwargs):
        super().__init__(*args, **kwargs)
        self.original = original


class InitError(SanicException): ...


class ExtensionNotFound(SanicException): ...
