from typing import Any

from pydantic import BaseModel


class MessageResponse(BaseModel):
    """Standard success message response."""

    message: str


class ErrorBody(BaseModel):
    code: str
    message: str
    details: Any = None


class ErrorResponse(BaseModel):
    """Consistent error envelope returned by all error handlers."""

    error: ErrorBody
