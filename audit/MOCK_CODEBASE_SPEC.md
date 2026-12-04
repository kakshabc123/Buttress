# Mock Codebase Specification (`audit/mock_codebase/`)

`audit/mock_codebase/` is a self-contained multi-package Python project (`shop`) designed to exercise Buttress's analysis, contracts, includes/profiles, external dependencies, remediation, baselines, caching, CLI, REST API, and Web UI.

## Packages & Modules
- `shop.domain`: `models.py`, `exceptions.py`, `pricing.py`, `__init__.py`
- `shop.infra`: `internal_pool.py`, `facade.py`, `db.py`, `legacy_crypto.py`, `__init__.py`
- `shop.services`: `order_service.py`, `billing_a.py`, `billing_b.py`, `report_svc.py`, `__init__.py`
- `shop.web`: `schemas.py`, `routes.py`, `__init__.py`
- `tests`: `test_pricing.py`, `test_order_service.py` (excluded by default `tests/**` exclude pattern; used for test-impact)

## Intentional Violations & Edge Cases
1. **Forbidden (`NoLegacyCrypto` via `base_rules.toml` include):** `shop.services.order_service` -> `shop.infra.legacy_crypto` (unused import, eligible for `remove_unused_forbidden_import`).
2. **Layers (`AppLayers`):**
   - `shop.domain.pricing` -> `shop.infra.db` (downward-layer breach: `domain` importing `infra`).
   - `shop.services.order_service` -> `shop.web.schemas` (upward-layer breach: `services` importing `web`, annotation-only, eligible for `type_checking_guard`).
3. **Public Interface (`InfraPublicInterface`, warning):** `shop.services.report_svc` -> `shop.infra.internal_pool` (bypasses `shop.infra.facade`, eligible for `replace_with_public_facade`).
4. **Acyclic Siblings (`ServicesAcyclicSiblings`):** `shop.services.billing_a` <-> `shop.services.billing_b` (2-node cycle).
5. **Protected (`DomainProtected`):** `shop.web.routes` -> `shop.domain.exceptions` (`shop.web` is not in `allowed_importers`).
6. **Module Policy (`[[modules]]` on `shop.web.routes`):** `shop.web.routes` imports `shop.domain.exceptions` and `shop.domain.models` (valid under `depends_on = ["shop.services.order_service", "shop.domain"]` if `shop.domain` prefix matches, or flagged if exact match—verify observed behavior).
7. **Deprecated Dependency (`[[deprecated_dependencies]]`):** `shop.services.order_service` -> `shop.infra.legacy_crypto` (warning).
8. **Stale Inline Ignore:** `# buttress: ignore[NonExistentRule]` in `shop.services.order_service` (stale/unmatched suppression, eligible for `remove_stale_ignore_comment`).
9. **External Dependencies:** `shop.infra.db` imports `pydantic` (declared) and `tomli` (undeclared in `pyproject.toml`).
10. **Dynamic / Conditional / Relative / Wildcard / Alias Imports:** `importlib.import_module("shop.infra.db")`, `if TYPE_CHECKING: from shop.domain.exceptions import PricingError`, `from . import internal_pool`, `from shop.domain import *`, `import shop.domain.models as dom_models`.
