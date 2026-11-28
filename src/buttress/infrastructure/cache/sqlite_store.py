"""SQLite metadata cache backend for incremental analysis.

Adheres strictly to ARCHITECTURE.md Section 9 and FEATURES.md Section 13 (TACH-37).
"""

from __future__ import annotations

import json
import sqlite3
import threading
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Generator, Optional

from buttress.domain.exceptions import CacheCorruptionError
from buttress.infrastructure.cache.models import CachedFileAnalysis


class SqliteCacheStore:
    """Robust SQLite persistent store for file AST metadata and graph snapshots."""

    SCHEMA_VERSION = "1"

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self._initialized = False
        self._init_lock = threading.Lock()
        self._local = threading.local()

    @property
    def _session_conn(self) -> Optional[sqlite3.Connection]:
        return getattr(self._local, "session_conn", None)

    @_session_conn.setter
    def _session_conn(self, conn: Optional[sqlite3.Connection]) -> None:
        self._local.session_conn = conn

    @contextmanager
    def session(self) -> Generator[None, None, None]:
        """Hold a per-thread SQLite connection and transaction open across batch operations."""
        if self._session_conn is not None:
            yield
            return
        self.initialize()
        conn = self._get_connection()
        self._session_conn = conn
        try:
            yield
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            self._session_conn = None
            conn.close()

    def _get_connection(self) -> sqlite3.Connection:
        """Create a connection with WAL mode and robust timeout settings."""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = None
        try:
            conn = sqlite3.connect(
                str(self.db_path),
                timeout=5.0,
                check_same_thread=False,
            )
            conn.execute("PRAGMA journal_mode=WAL;")
            conn.execute("PRAGMA synchronous=NORMAL;")
            conn.execute("PRAGMA busy_timeout=5000;")
            conn.row_factory = sqlite3.Row
            return conn
        except sqlite3.DatabaseError as exc:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass
            raise CacheCorruptionError(
                cache_file=str(self.db_path),
                reason=f"Failed to open cache database: {exc}",
            ) from exc

    def initialize(self) -> None:
        """Ensure schema tables and indices exist."""
        with self._init_lock:
            if self._initialized:
                return
            try:
                conn = self._get_connection()
                try:
                    with conn:
                        conn.execute("""
                            CREATE TABLE IF NOT EXISTS file_cache (
                                file_path TEXT PRIMARY KEY,
                                content_hash TEXT NOT NULL,
                                mtime REAL NOT NULL,
                                size_bytes INTEGER NOT NULL,
                                data_json TEXT NOT NULL,
                                updated_at REAL NOT NULL
                            );
                        """)
                        conn.execute("CREATE INDEX IF NOT EXISTS idx_file_hash ON file_cache(content_hash);")

                        conn.execute("""
                            CREATE TABLE IF NOT EXISTS graph_cache (
                                key TEXT PRIMARY KEY,
                                graph_json TEXT NOT NULL,
                                node_count INTEGER NOT NULL,
                                edge_count INTEGER NOT NULL,
                                created_at REAL NOT NULL
                            );
                        """)

                        conn.execute("""
                            CREATE TABLE IF NOT EXISTS cache_meta (
                                key TEXT PRIMARY KEY,
                                val TEXT NOT NULL
                            );
                        """)
                        conn.execute(
                            "INSERT OR REPLACE INTO cache_meta(key, val) VALUES ('schema_version', ?);",
                            (self.SCHEMA_VERSION,),
                        )
                    self._initialized = True
                finally:
                    conn.close()
            except sqlite3.DatabaseError as exc:
                raise CacheCorruptionError(
                    cache_file=str(self.db_path),
                    reason=f"Failed to initialize cache database: {exc}",
                ) from exc

    def get_file(self, file_path: str, content_hash: str) -> Optional[CachedFileAnalysis]:
        """Retrieve cached analysis if the file path and content hash match."""
        self.initialize()
        conn = self._session_conn or self._get_connection()
        owns_conn = self._session_conn is None
        try:
            cur = conn.execute(
                "SELECT content_hash, mtime, size_bytes, data_json FROM file_cache WHERE file_path = ? AND content_hash = ?;",
                (file_path, content_hash),
            )
            row = cur.fetchone()
            if not row:
                return None

            data = json.loads(row["data_json"])
            return CachedFileAnalysis(
                file_path=file_path,
                content_hash=row["content_hash"],
                mtime=row["mtime"],
                size_bytes=row["size_bytes"],
                raw_imports=data.get("raw_imports", []),
                suppressions=data.get("suppressions", []),
                public_symbols=data.get("public_symbols", []),
            )
        except (sqlite3.DatabaseError, json.JSONDecodeError):
            return None
        finally:
            if owns_conn:
                conn.close()

    def put_file(self, analysis: CachedFileAnalysis) -> None:
        """Store or update file analysis metadata."""
        self.initialize()
        conn = self._session_conn or self._get_connection()
        owns_conn = self._session_conn is None
        try:
            payload = {
                "raw_imports": analysis.raw_imports,
                "suppressions": analysis.suppressions,
                "public_symbols": analysis.public_symbols,
            }
            if owns_conn:
                with conn:
                    conn.execute(
                        """
                        INSERT OR REPLACE INTO file_cache (file_path, content_hash, mtime, size_bytes, data_json, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?);
                        """,
                        (
                            analysis.file_path,
                            analysis.content_hash,
                            analysis.mtime,
                            analysis.size_bytes,
                            json.dumps(payload),
                            time.time(),
                        ),
                    )
            else:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO file_cache (file_path, content_hash, mtime, size_bytes, data_json, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?);
                    """,
                    (
                        analysis.file_path,
                        analysis.content_hash,
                        analysis.mtime,
                        analysis.size_bytes,
                        json.dumps(payload),
                        time.time(),
                    ),
                )
        finally:
            if owns_conn:
                conn.close()

    def get_graph(self, key: str) -> Optional[str]:
        """Retrieve cached dependency graph JSON snapshot."""
        self.initialize()
        conn = self._get_connection()
        try:
            cur = conn.execute("SELECT graph_json FROM graph_cache WHERE key = ?;", (key,))
            row = cur.fetchone()
            return row["graph_json"] if row else None
        except sqlite3.DatabaseError:
            return None
        finally:
            conn.close()

    def put_graph(self, key: str, graph_json: str, node_count: int, edge_count: int) -> None:
        """Store dependency graph JSON snapshot."""
        self.initialize()
        conn = self._get_connection()
        try:
            with conn:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO graph_cache (key, graph_json, node_count, edge_count, created_at)
                    VALUES (?, ?, ?, ?, ?);
                    """,
                    (key, graph_json, node_count, edge_count, time.time()),
                )
        finally:
            conn.close()

    def clear(self) -> None:
        """Purge all entries from the cache database."""
        self.initialize()
        conn = self._get_connection()
        try:
            with conn:
                conn.execute("DELETE FROM file_cache;")
                conn.execute("DELETE FROM graph_cache;")
            conn.execute("VACUUM;")
        finally:
            conn.close()

    def get_stats(self) -> dict[str, Any]:
        """Retrieve cache volume metrics."""
        self.initialize()
        conn = self._get_connection()
        try:
            cur_files = conn.execute("SELECT COUNT(*) as count FROM file_cache;").fetchone()
            cur_graphs = conn.execute("SELECT COUNT(*) as count FROM graph_cache;").fetchone()
            file_count = cur_files["count"] if cur_files else 0
            graph_count = cur_graphs["count"] if cur_graphs else 0

            db_size = self.db_path.stat().st_size if self.db_path.exists() else 0

            return {
                "file_count": file_count,
                "graph_snapshot_count": graph_count,
                "db_size_bytes": db_size,
                "db_path": str(self.db_path),
            }
        finally:
            conn.close()

    def verify(self) -> bool:
        """Run SQLite integrity check."""
        try:
            self.initialize()
            conn = self._get_connection()
            try:
                cur = conn.execute("PRAGMA quick_check;")
                row = cur.fetchone()
                return row is not None and row[0].lower() == "ok"
            except sqlite3.DatabaseError:
                return False
            finally:
                conn.close()
        except (CacheCorruptionError, sqlite3.DatabaseError):
            return False
