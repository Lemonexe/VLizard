from typing import TypeVar
from flask import request
from pydantic import BaseModel, ConfigDict, ValidationError
from werkzeug.exceptions import BadRequest


class RequestBody(BaseModel):
    """Base model for JSON request bodies."""

    model_config = ConfigDict(strict=True, extra='forbid', allow_inf_nan=False)


class RequestValidationError(BadRequest):
    """The JSON body failed request validation."""


Body = TypeVar('Body', bound=RequestBody)


def parse_request_body(schema: type[Body]) -> Body:
    """Parse and validate the current request's JSON body."""
    data = request.get_json()
    try:
        return schema.model_validate(data)
    except ValidationError as exc:
        details = exc.errors(include_url=False, include_context=False, include_input=False)
        messages = [_format_error(detail) for detail in details[:3]]
        if len(details) > len(messages):
            messages.append(f'{len(details) - len(messages)} more validation errors.')
        raise RequestValidationError(' '.join(messages)) from exc


def _format_error(detail):
    if detail['type'] == 'model_type':
        return 'Request body must be a JSON object.'

    field = ''.join(f'[{part}]' if isinstance(part, int) else f'.{part}' for part in detail['loc']).removeprefix('.')
    message = detail['msg'].removeprefix('Value error, ').rstrip('.')
    return f'{field} — {message}.' if field else f'{message}.'
