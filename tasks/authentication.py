from __future__ import annotations

import jwt
from datetime import datetime, timedelta, timezone
from typing import Any

from django.conf import settings
from rest_framework import authentication, exceptions
from rest_framework.request import Request

from .models import User


def generate_token(user: User) -> str:
    """Generate a JWT token for a user."""
    payload: dict[str, Any] = {
        'sub': user.email,
        'userId': str(user.user_id),
        'orgId': str(user.org_id),
        'isAdmin': user.is_admin,
        'iat': datetime.now(timezone.utc),
        'exp': datetime.now(timezone.utc) + timedelta(hours=settings.JWT_EXPIRATION_HOURS),
    }
    token = jwt.encode(payload, settings.JWT_SECRET, algorithm='HS256')
    # jwt.encode returns str in PyJWT >= 2.0
    if isinstance(token, bytes):
        return token.decode('utf-8')
    return str(token)


def decode_token(token: str) -> dict[str, Any]:
    """Decode a JWT token and return the payload."""
    try:
        payload: dict[str, Any] = jwt.decode(token, settings.JWT_SECRET, algorithms=['HS256'])
        return payload
    except jwt.ExpiredSignatureError:
        raise exceptions.AuthenticationFailed('Token has expired')
    except jwt.InvalidTokenError:
        raise exceptions.AuthenticationFailed('Invalid token')


def get_token_expiry(token: str) -> int | None:
    """Get the expiration timestamp from a token."""
    try:
        payload: dict[str, Any] = jwt.decode(token, settings.JWT_SECRET, algorithms=['HS256'])
        exp = payload.get('exp')
        if isinstance(exp, int):
            return exp
        return None
    except jwt.InvalidTokenError:
        return None


class JWTAuthentication(authentication.BaseAuthentication):
    """Custom JWT authentication class."""

    def authenticate(self, request: Request) -> tuple[User, str] | None:
        auth_header = request.headers.get('Authorization')
        if not auth_header:
            return None

        try:
            prefix, token = auth_header.split(' ')
            if prefix.lower() != 'bearer':
                return None
        except ValueError:
            return None

        try:
            payload = decode_token(token)
        except exceptions.AuthenticationFailed:
            return None

        try:
            user = User.objects.get(user_id=payload['userId'])
        except User.DoesNotExist:
            raise exceptions.AuthenticationFailed('User not found')

        # Store JWT info on request for easy access
        setattr(request, 'jwt_payload', payload)

        return (user, token)

    def authenticate_header(self, request: Request) -> str:
        return 'Bearer'


class JWTInfo:
    """Container for JWT payload information."""

    def __init__(self, payload: dict[str, Any]) -> None:
        self.org_id: str | None = payload.get('orgId')
        self.user_id: str | None = payload.get('userId')
        self.email: str | None = payload.get('sub')
        self.is_admin: bool = payload.get('isAdmin', False)
