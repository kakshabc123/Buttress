"""Unit tests for the Buttress exception hierarchy."""

from buttress.domain.exceptions import (
    ButtressError,
    CacheCorruptionError,
    InvalidModulePatternError,
    InvalidRelativeImportError,
    LockTimeoutError,
    MissingConfigurationError,
    PythonSyntaxAnalysisError,
    UnknownContractTypeError,
)


class TestExceptions:
    def test_base_buttress_error(self) -> None:
        err = ButtressError(
            "Sample error",
            error_code="ERR_CUSTOM",
            resource="file.py",
            remediation="Check configuration",
        )
        msg = str(err)
        assert "[ERR_CUSTOM] Sample error" in msg
        assert "Resource: file.py" in msg
        assert "Remediation: Check configuration" in msg

    def test_configuration_errors(self) -> None:
        missing_cfg = MissingConfigurationError()
        assert missing_cfg.error_code == "CFG_MISSING"
        assert "buttress init" in missing_cfg.remediation

        unknown_contract = UnknownContractTypeError(
            "magic_rule", available_types=["layers", "forbidden"]
        )
        assert unknown_contract.error_code == "CFG_UNKNOWN_CONTRACT_TYPE"
        assert "magic_rule" in str(unknown_contract)
        assert "layers, forbidden" in str(unknown_contract)

        pattern_err = InvalidModulePatternError("???", "invalid regex")
        assert pattern_err.error_code == "CFG_INVALID_PATTERN"

    def test_source_analysis_error(self) -> None:
        syntax_err = PythonSyntaxAnalysisError(
            file_path="src/bad.py",
            line=42,
            column=5,
            syntax_error_message="invalid syntax",
        )
        assert syntax_err.error_code == "SRC_SYNTAX_ERROR"
        assert "bad.py" in str(syntax_err)
        assert "line 42" in str(syntax_err)

    def test_resolution_error(self) -> None:
        rel_err = InvalidRelativeImportError(
            import_string="...sibling",
            source_file="src/mod.py",
            line=5,
            package_depth=1,
            attempted_depth=3,
        )
        assert rel_err.error_code == "RES_RELATIVE_OUT_OF_BOUNDS"
        assert "(3 > 1)" in str(rel_err)

    def test_infrastructure_error(self) -> None:
        lock_err = LockTimeoutError("cache.lock", 5.0)
        assert lock_err.error_code == "INF_LOCK_TIMEOUT"
        assert "5.0 seconds" in str(lock_err)

        cache_corrupt = CacheCorruptionError("index.db", "CRC mismatch")
        assert cache_corrupt.error_code == "INF_CACHE_CORRUPT"

