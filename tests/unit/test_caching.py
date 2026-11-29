"""Unit tests for SQLite metadata caching and incremental analysis (Milestone 10)."""

from pathlib import Path

from buttress.analysis.scanner import ProjectScanner
from buttress.configuration.models import ButtressConfig
from buttress.domain.import_statement import ImportKind, ImportStatement
from buttress.domain.module import SourceLocation
from buttress.domain.suppression import Suppression, SuppressionKind
from buttress.infrastructure.cache.manager import CacheManager
from buttress.infrastructure.cache.models import CachedFileAnalysis
from buttress.infrastructure.cache.sqlite_store import SqliteCacheStore


class TestSqliteCacheStore:
    def test_initialize_and_verify(self, tmp_path: Path) -> None:
        db_path = tmp_path / "metadata.sqlite3"
        store = SqliteCacheStore(db_path)
        assert store.verify() is True
        assert db_path.exists()

    def test_put_and_get_file(self, tmp_path: Path) -> None:
        db_path = tmp_path / "metadata.sqlite3"
        store = SqliteCacheStore(db_path)

        loc = SourceLocation(Path("src/foo.py"), 10, 2)
        stmt = ImportStatement(
            source_module="foo",
            target_module="bar",
            location=loc,
            kind=ImportKind.DIRECT,
            imported_symbol="my_func",
        )
        supp = Suppression(
            kind=SuppressionKind.INLINE_COMMENT,
            source_module="foo",
            target_module="bar",
            rule_name="ForbiddenRule",
            location=loc,
        )

        analysis = CachedFileAnalysis.from_analysis(
            file_path=Path("src/foo.py"),
            content_hash="abc123hash",
            mtime=12345.67,
            size_bytes=420,
            raw_imports=[stmt],
            suppressions=[supp],
            public_symbols=["my_func"],
        )

        store.put_file(analysis)

        # Retrieve with matching hash
        cached = store.get_file("src/foo.py", "abc123hash")
        assert cached is not None
        assert cached.content_hash == "abc123hash"
        assert cached.public_symbols == ["my_func"]

        # Reconstructed objects
        reconstructed_stmts = cached.to_import_statements()
        assert len(reconstructed_stmts) == 1
        assert reconstructed_stmts[0].target_module == "bar"
        assert reconstructed_stmts[0].imported_symbol == "my_func"

        reconstructed_supps = cached.to_suppressions()
        assert len(reconstructed_supps) == 1
        assert reconstructed_supps[0].rule_name == "ForbiddenRule"

        # Query with mismatched hash -> returns None (invalidation)
        assert store.get_file("src/foo.py", "different_hash") is None

    def test_put_and_get_graph_snapshot(self, tmp_path: Path) -> None:
        db_path = tmp_path / "metadata.sqlite3"
        store = SqliteCacheStore(db_path)

        store.put_graph("commit_123", '{"nodes": ["a", "b"]}', node_count=2, edge_count=1)
        graph_json = store.get_graph("commit_123")
        assert graph_json == '{"nodes": ["a", "b"]}'
        assert store.get_graph("unknown_key") is None

    def test_stats_and_clear(self, tmp_path: Path) -> None:
        db_path = tmp_path / "metadata.sqlite3"
        store = SqliteCacheStore(db_path)

        analysis = CachedFileAnalysis(
            file_path="foo.py",
            content_hash="hash1",
            mtime=1.0,
            size_bytes=10,
        )
        store.put_file(analysis)

        stats = store.get_stats()
        assert stats["file_count"] == 1

        store.clear()
        stats_cleared = store.get_stats()
        assert stats_cleared["file_count"] == 0


class TestCacheManager:
    def test_cache_disabled_bypasses(self, tmp_path: Path) -> None:
        mgr = CacheManager(cache_dir=tmp_path, enabled=False)
        assert mgr.get_cached_file(Path("a.py"), "hash") is None

        # putting file does not create db
        mgr.put_cached_file(Path("a.py"), "hash", 1.0, 10, [], [])
        assert not (tmp_path / "metadata.sqlite3").exists()

    def test_incremental_scanner_integration(self, tmp_path: Path) -> None:
        project_root = tmp_path / "project"
        src = project_root / "src" / "pkg"
        src.mkdir(parents=True)
        (src / "__init__.py").write_text("", encoding="utf-8")
        file_a = src / "a.py"
        file_b = src / "b.py"
        file_a.write_text("import pkg.b\n", encoding="utf-8")
        file_b.write_text("x = 1\n", encoding="utf-8")

        cache_dir = tmp_path / "cache"
        cache_mgr = CacheManager(cache_dir=cache_dir, enabled=True)

        config = ButtressConfig(source_roots=["src"])
        scanner = ProjectScanner(cache_manager=cache_mgr)

        # 1. First scan - populates cache
        res1 = scanner.scan(project_root, config)
        assert res1.scanned_files_count >= 2

        stats1 = cache_mgr.get_stats()
        assert stats1["file_count"] >= 2

        # 2. Second scan - unchanged files hit cache
        res2 = scanner.scan(project_root, config)
        assert res2.graph.has_edge("pkg.a", "pkg.b")

        # 3. Modify file_a to import nothing
        file_a.write_text("y = 2\n", encoding="utf-8")
        res3 = scanner.scan(project_root, config)
        assert not res3.graph.has_edge("pkg.a", "pkg.b")

    def test_warm_session_preloads_cache_without_writes(self, tmp_path: Path) -> None:
        db_path = tmp_path / "metadata.sqlite3"
        store1 = SqliteCacheStore(db_path)
        for i in range(10):
            store1.put_file(
                CachedFileAnalysis(
                    file_path=f"src/mod_{i}.py",
                    content_hash=f"hash_{i}",
                    mtime=1.0,
                    size_bytes=10,
                )
            )

        # Fresh store simulating a new Project.open() invocation
        store2 = SqliteCacheStore(db_path)
        db_mod_time_before = db_path.stat().st_mtime_ns
        with store2.session():
            for i in range(10):
                hit = store2.get_file(f"src/mod_{i}.py", f"hash_{i}")
                assert hit is not None
                assert hit.content_hash == f"hash_{i}"
            assert store2.get_file("src/mod_0.py", "wrong_hash") is None

        assert store2._initialized is True
        assert db_path.stat().st_mtime_ns == db_mod_time_before
