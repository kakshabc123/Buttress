"""High-level cache orchestration manager.

Coordinates cache retrieval and storage during static analysis workflows.
"""

from __future__ import annotations

import sqlite3
from contextlib import ExitStack, contextmanager
from pathlib import Path
from typing import Any, Generator, Optional

from buttress.domain.exceptions import CacheCorruptionError, CacheError
from buttress.domain.import_statement import ImportStatement
from buttress.domain.suppression import Suppression
from buttress.infrastructure.cache.models import CachedFileAnalysis
from buttress.infrastructure.cache.sqlite_store import SqliteCacheStore


class CacheManager:
    """Manages metadata cache querying, storage, and invalidation."""

    def __init__(self, cache_dir: Path, enabled: bool = True, force_refresh: bool = False) -> None:
        self.cache_dir = cache_dir
        self.enabled = enabled
        self.force_refresh = force_refresh
        self._store: Optional[SqliteCacheStore] = None

    @property
    def store(self) -> SqliteCacheStore:
        if self._store is None:
            db_path = self.cache_dir / "metadata.sqlite3"
            self._store = SqliteCacheStore(db_path)
        return self._store

    def _recover_corrupt_cache(self) -> None:
        """Self-healing: unlink corrupted SQLite database and reset store."""
        db_path = self.cache_dir / "metadata.sqlite3"
        try:
            if db_path.exists():
                db_path.unlink(missing_ok=True)
            for journal in self.cache_dir.glob("metadata.sqlite3*"):
                journal.unlink(missing_ok=True)
        except OSError:
            pass
        self._store = None

    def get_cached_file(
        self,
        file_path: Path,
        content_hash: str,
        *,
        source_module: Optional[str] = None,
        relative_path: Optional[Path] = None,
    ) -> Optional[CachedFileAnalysis]:
        """Query cache for previously extracted file AST metadata."""
        if not self.enabled or self.force_refresh:
            return None
        try:
            return self.store.get_file(
                file_path.as_posix(),
                content_hash,
                source_module=source_module,
                relative_path=relative_path.as_posix() if relative_path is not None else None,
            )
        except (CacheCorruptionError, CacheError, sqlite3.DatabaseError):
            self._recover_corrupt_cache()
            return None

    def put_cached_file(
        self,
        file_path: Path,
        content_hash: str,
        mtime: float,
        size_bytes: int,
        raw_imports: list[ImportStatement],
        suppressions: list[Suppression],
        public_symbols: Optional[list[str]] = None,
        *,
        source_module: str = "",
        relative_path: Optional[Path] = None,
    ) -> None:
        """Store extracted file metadata in SQLite cache."""
        if not self.enabled:
            return
        try:
            analysis = CachedFileAnalysis.from_analysis(
                file_path=file_path,
                content_hash=content_hash,
                mtime=mtime,
                size_bytes=size_bytes,
                raw_imports=raw_imports,
                suppressions=suppressions,
                public_symbols=public_symbols,
                source_module=source_module,
                relative_path=relative_path,
            )
            self.store.put_file(analysis)
        except (CacheCorruptionError, CacheError, sqlite3.DatabaseError):
            self._recover_corrupt_cache()

    def get_cached_graph(self, key: str) -> Optional[str]:
        """Retrieve serialized dependency graph JSON if valid."""
        if not self.enabled or self.force_refresh:
            return None
        try:
            return self.store.get_graph(key)
        except (CacheCorruptionError, CacheError, sqlite3.DatabaseError):
            self._recover_corrupt_cache()
            return None

    def put_cached_graph(self, key: str, graph_json: str, node_count: int, edge_count: int) -> None:
        """Cache serialized dependency graph JSON."""
        if not self.enabled:
            return
        try:
            self.store.put_graph(key, graph_json, node_count, edge_count)
        except (CacheCorruptionError, CacheError, sqlite3.DatabaseError):
            self._recover_corrupt_cache()

    @contextmanager
    def session(self) -> Generator[None, None, None]:
        """Batch cache lookups and writes into a single SQLite session when enabled."""
        if not self.enabled:
            yield
            return

        stack = ExitStack()
        try:
            stack.enter_context(self.store.session())
        except (CacheCorruptionError, CacheError, sqlite3.DatabaseError):
            self._recover_corrupt_cache()
            try:
                stack.enter_context(self.store.session())
            except (CacheCorruptionError, CacheError, sqlite3.DatabaseError):
                # Allow scan to proceed uncached if SQLite session cannot initialize
                stack = ExitStack()

        with stack:
            try:
                yield
            except (CacheCorruptionError, CacheError, sqlite3.DatabaseError):
                self._recover_corrupt_cache()

    def clear(self) -> None:
        """Purge all stored cache entries."""
        if self.enabled:
            self.store.clear()

    def get_stats(self) -> dict[str, Any]:
        """Return cache volume metrics."""
        if not self.enabled:
            return {"enabled": False, "file_count": 0, "graph_snapshot_count": 0, "db_size_bytes": 0}
        stats = self.store.get_stats()
        stats["enabled"] = True
        return stats

    def verify(self) -> bool:
        """Verify cache integrity."""
        if not self.enabled:
            return True
        return self.store.verify()

