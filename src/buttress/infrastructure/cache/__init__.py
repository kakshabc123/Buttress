"""Analysis metadata caching and incremental analysis subsystem.

Adheres strictly to ARCHITECTURE.md Section 9 and FEATURES.md Section 13.
"""

from buttress.infrastructure.cache.manager import CacheManager
from buttress.infrastructure.cache.models import CachedFileAnalysis
from buttress.infrastructure.cache.sqlite_store import SqliteCacheStore

__all__ = [
    "SqliteCacheStore",
    "CachedFileAnalysis",
    "CacheManager",
]

