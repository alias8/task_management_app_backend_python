from __future__ import annotations

from typing import Any

from rest_framework.request import Request
from rest_framework_simplejwt.authentication import JWTAuthentication as SimpleJWTAuthentication
from rest_framework_simplejwt.tokens import AccessToken

from .models import User


def generate_token(user: User) -> str:
    """Generate a JWT access token for a user using simplejwt."""
    from .serializers import CustomTokenObtainPairSerializer
    refresh = CustomTokenObtainPairSerializer.get_token(user)
    return str(refresh.access_token)


def get_token_expiry(token: str) -> int | None:
    """Get the expiration timestamp from a token."""
    try:
        access_token = AccessToken(token)
        exp = access_token.get('exp')
        if isinstance(exp, int):
            return exp
        return None
    except Exception:
        return None


def generate_refresh_token(user: User) -> str:
    """Generate a JWT refresh token for a user."""
    from .serializers import CustomTokenObtainPairSerializer
    refresh = CustomTokenObtainPairSerializer.get_token(user)
    return str(refresh)


class JWTAuthentication(SimpleJWTAuthentication):
    """Custom JWT authentication class that stores payload on request."""

    def authenticate(self, request: Request) -> tuple[User, AccessToken] | None:
        result = super().authenticate(request)
        if result is None:
            return None

        user, validated_token = result

        # Store JWT payload on request for easy access
        payload: dict[str, Any] = {
            'sub': validated_token.get('sub'),
            'userId': str(validated_token.get('userId') or validated_token.get('user_id')),
            'orgId': validated_token.get('orgId'),
            'isAdmin': validated_token.get('isAdmin', False),
        }
        setattr(request, 'jwt_payload', payload)

        return (user, validated_token)  # type: ignore[return-value]


class JWTInfo:
    """Container for JWT payload information."""

    def __init__(self, payload: dict[str, Any]) -> None:
        self.org_id: str | None = payload.get('orgId')
        self.user_id: str | None = payload.get('userId')
        self.email: str | None = payload.get('sub')
        self.is_admin: bool = payload.get('isAdmin', False)
