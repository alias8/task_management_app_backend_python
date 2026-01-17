import time
from collections import defaultdict
from threading import Lock
from django.conf import settings
from django.http import JsonResponse


class RateLimitMiddleware:
    """Rate limiting middleware similar to Java's Bucket4j implementation."""

    def __init__(self, get_response):
        self.get_response = get_response
        self.rate_limits = defaultdict(lambda: {'tokens': 0, 'last_update': 0})
        self.lock = Lock()

    def __call__(self, request):
        # Skip rate limiting for health endpoints
        if request.path in ['/health', '/health/'] or request.path.startswith('/actuator/health'):
            return self.get_response(request)

        # Determine rate limit based on authentication
        is_authenticated = hasattr(request, 'user') and request.user and hasattr(request.user, 'user_id')

        if is_authenticated:
            key = f"user:{request.user.user_id}"
            max_tokens = settings.RATE_LIMIT_AUTHENTICATED
        else:
            key = f"ip:{self._get_client_ip(request)}"
            max_tokens = settings.RATE_LIMIT_UNAUTHENTICATED

        # Check rate limit
        allowed, remaining, retry_after = self._check_rate_limit(key, max_tokens)

        if not allowed:
            response = JsonResponse(
                {'error': 'Rate limit exceeded. Please try again later.'},
                status=429
            )
            response['X-Rate-Limit-Remaining'] = '0'
            response['X-Rate-Limit-Retry-After-Seconds'] = str(retry_after)
            return response

        response = self.get_response(request)
        response['X-Rate-Limit-Remaining'] = str(remaining)
        return response

    def _check_rate_limit(self, key, max_tokens):
        """Token bucket algorithm for rate limiting."""
        current_time = time.time()
        refill_rate = max_tokens / 60.0  # tokens per second

        with self.lock:
            bucket = self.rate_limits[key]
            time_passed = current_time - bucket['last_update']

            # Refill tokens based on time passed
            bucket['tokens'] = min(
                max_tokens,
                bucket['tokens'] + time_passed * refill_rate
            )
            bucket['last_update'] = current_time

            if bucket['tokens'] >= 1:
                bucket['tokens'] -= 1
                return True, int(bucket['tokens']), 0
            else:
                # Calculate retry after
                retry_after = int((1 - bucket['tokens']) / refill_rate) + 1
                return False, 0, retry_after

    def _get_client_ip(self, request):
        """Get client IP from request, checking proxy headers."""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            return x_forwarded_for.split(',')[0].strip()

        x_real_ip = request.META.get('HTTP_X_REAL_IP')
        if x_real_ip:
            return x_real_ip

        return request.META.get('REMOTE_ADDR', '127.0.0.1')
