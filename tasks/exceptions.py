from __future__ import annotations

from typing import Any

from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status


class UnauthorizedException(Exception):
    """Custom exception for unauthorized access."""
    pass


class RateLimitExceededException(Exception):
    """Custom exception for rate limit exceeded."""
    pass


def custom_exception_handler(exc: Exception, context: dict[str, Any]) -> Response | None:
    """Custom exception handler for DRF."""
    response = exception_handler(exc, context)

    if response is not None:
        return response

    if isinstance(exc, UnauthorizedException):
        return Response(
            {'error': str(exc) or 'Unauthorized'},
            status=status.HTTP_401_UNAUTHORIZED
        )

    if isinstance(exc, RateLimitExceededException):
        return Response(
            {'error': 'Rate limit exceeded. Please try again later.'},
            status=status.HTTP_429_TOO_MANY_REQUESTS
        )

    if isinstance(exc, ValueError):
        return Response(
            {'error': str(exc)},
            status=status.HTTP_400_BAD_REQUEST
        )

    return None
