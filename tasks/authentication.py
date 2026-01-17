import jwt
from datetime import datetime, timedelta, timezone
from django.conf import settings
from rest_framework import authentication, exceptions
from .models import User


def generate_token(user):
    """Generate a JWT token for a user."""
    payload = {
        'sub': user.email,
        'userId': str(user.user_id),
        'orgId': str(user.org_id),
        'isAdmin': user.is_admin,
        'iat': datetime.now(timezone.utc),
        'exp': datetime.now(timezone.utc) + timedelta(hours=settings.JWT_EXPIRATION_HOURS),
    }
    token = jwt.encode(payload, settings.JWT_SECRET, algorithm='HS256')
    return token


def decode_token(token):
    """Decode a JWT token and return the payload."""
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=['HS256'])
        return payload
    except jwt.ExpiredSignatureError:
        raise exceptions.AuthenticationFailed('Token has expired')
    except jwt.InvalidTokenError:
        raise exceptions.AuthenticationFailed('Invalid token')


def get_token_expiry(token):
    """Get the expiration timestamp from a token."""
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=['HS256'])
        return payload.get('exp')
    except jwt.InvalidTokenError:
        return None


class JWTAuthentication(authentication.BaseAuthentication):
    """Custom JWT authentication class."""

    def authenticate(self, request):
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
        request.jwt_payload = payload

        return (user, token)

    def authenticate_header(self, request):
        return 'Bearer'


class JWTInfo:
    """Container for JWT payload information."""
    def __init__(self, payload):
        self.org_id = payload.get('orgId')
        self.user_id = payload.get('userId')
        self.email = payload.get('sub')
        self.is_admin = payload.get('isAdmin', False)
