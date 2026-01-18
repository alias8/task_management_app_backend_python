"""Cache utilities for Redis caching."""
from __future__ import annotations

from typing import Any
from uuid import UUID

from django.core.cache import cache


# Cache key generators
def get_analytics_cache_key() -> str:
    """Get cache key for global analytics."""
    return "analytics:global"


def get_analytics_by_page_cache_key() -> str:
    """Get cache key for analytics by page."""
    return "analytics:by_page"


def get_task_list_cache_key(org_id: UUID, page: int, size: int) -> str:
    """Get cache key for paginated task list."""
    return f"tasks:org:{org_id}:page:{page}:size:{size}"


def get_user_list_cache_key(org_id: UUID) -> str:
    """Get cache key for user list."""
    return f"users:org:{org_id}"


# Cache operations
def cache_get(key: str) -> Any | None:
    """Get value from cache."""
    try:
        return cache.get(key)
    except Exception:
        return None


def cache_set(key: str, value: Any, ttl: int) -> bool:
    """Set value in cache with TTL."""
    try:
        cache.set(key, value, ttl)
        return True
    except Exception:
        return False


def cache_delete(key: str) -> bool:
    """Delete a cache key."""
    try:
        cache.delete(key)
        return True
    except Exception:
        return False


# Invalidation helpers
def invalidate_analytics_cache() -> None:
    """Invalidate all analytics caches."""
    cache_delete(get_analytics_cache_key())
    cache_delete(get_analytics_by_page_cache_key())


def invalidate_task_cache(org_id: UUID) -> None:
    """Invalidate all task list caches for an organization."""
    try:
        pattern = f"tasks:org:{org_id}:*"
        cache.delete_pattern(pattern)
    except Exception:
        pass


def invalidate_user_cache(org_id: UUID) -> None:
    """Invalidate user list cache for an organization."""
    cache_delete(get_user_list_cache_key(org_id))
