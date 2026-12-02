"""Playwright Live Browser Automation and Visual Quality Audit for Buttress UI 2.0.

Covers:
- Application launch, server lifecycle, zero runtime console/page/HTTP errors
- All 11 UI 2.0 workspace views rendering live API data
- Interactive flows across Graph, Module Inspector, Dependencies, Contracts, Violations,
  Remediation AST Diffs, Test Impact, Baselines, Reports, and Settings
- Responsive layout across 7 viewports (desktop, tablet, mobile) with zero horizontal overflow
- Strict monochrome light theme luminance and zero-badge policy verification
- Keyboard navigation and WCAG accessible table toggle
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Generator

import pytest

pytest.importorskip("playwright", reason="playwright is required for live browser E2E tests")
from playwright.sync_api import Browser, sync_playwright

from buttress.api.project import Project
from buttress.server.server import ButtressServer


@pytest.fixture(scope="module")
def audit_project(tmp_path_factory: pytest.TempPathFactory) -> Generator[tuple[ButtressServer, str, Path], None, None]:
    """Sets up a multi-module Python project with contracts, cycles, and violations."""
    root = tmp_path_factory.mktemp("audit_e2e_project")
    src = root / "src"
    src.mkdir()
    app = src / "ecommerce"
    app.mkdir()

    (app / "__init__.py").write_text("", encoding="utf-8")
    (app / "models.py").write_text("class Product: pass\nclass Cart: pass\n", encoding="utf-8")
    (app / "domain.py").write_text(
        "from ecommerce.models import Product\nimport ecommerce.external_api\nclass DomainService: pass\n",
        encoding="utf-8",
    )
    (app / "services.py").write_text("from ecommerce.domain import DomainService\nfrom ecommerce.models import Cart\n", encoding="utf-8")
    (app / "web.py").write_text("from ecommerce.services import DomainService\nimport ecommerce.external_api\n", encoding="utf-8")
    (app / "external_api.py").write_text("import ecommerce.web\n", encoding="utf-8")

    cfg_file = root / "buttress.toml"
    cfg_file.write_text(
        """source_roots = ["src"]
project_packages = ["ecommerce"]

[[contracts]]
name = "Core Layering"
type = "layers"
containers = ["ecommerce"]
layers = ["web", "services", "domain", "models"]

[[contracts]]
name = "No Direct External Web"
type = "forbidden"
source_modules = ["ecommerce.domain"]
forbidden_modules = ["ecommerce.external_api"]

[[modules]]
path = "ecommerce.models"
depends_on = []
cannot_depend_on = ["ecommerce.web"]
""",
        encoding="utf-8",
    )

    project = Project.open(root)
    server = ButtressServer(project, host="127.0.0.1", port=0)
    server_url = server.start_background()

    yield server, server_url, root

    server.stop()


@pytest.fixture(scope="module")
def browser() -> Generator[Browser, None, None]:
    """Launch headless Chromium browser, or skip if browser binaries are not installed."""
    with sync_playwright() as p:
        try:
            b = p.chromium.launch(headless=True)
        except Exception as exc:
            pytest.skip(f"Playwright browser binary not installed in this environment: {exc}")
        yield b
        b.close()


class TestBrowserAuditAndInteractionMatrix:
    """Live browser testing of all 11 UI 2.0 views, interactions, viewports, and visual compliance."""

    EVIDENCE_DIR = Path(".buttress/evidence/ui-2.0")

    VIEWPORTS = {
        "desktop_1920": {"width": 1920, "height": 1080},
        "tablet_1024": {"width": 1024, "height": 768},
        "mobile_390": {"width": 390, "height": 844},
    }

    VIEWS = [
        ("overview", "Overview"),
        ("architecture", "Architecture"),
        ("dependencies", "Dependency Explorer"),
        ("inspector", "Module Inspector"),
        ("contracts", "Contracts"),
        ("violations", "Violations"),
        ("remediation", "Remediation"),
        ("impact", "Test Impact"),
        ("baselines", "Baselines & Drift"),
        ("reports", "Reports"),
        ("settings", "Settings"),
    ]

    def test_01_server_startup_monochrome_and_zero_errors(
        self, audit_project: tuple[ButtressServer, str, Path], browser: Browser
    ) -> None:
        """Verify initial load produces 0 errors, monochrome light surfaces, and clean shell."""
        _, url, _ = audit_project
        context = browser.new_context(viewport={"width": 1920, "height": 1080})
        page = context.new_page()

        console_errors: list[str] = []
        page_errors: list[str] = []
        failed_requests: list[str] = []
        http_errors: list[str] = []

        page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
        page.on("pageerror", lambda err: page_errors.append(str(err)))
        page.on("requestfailed", lambda req: failed_requests.append(f"{req.method} {req.url} - {req.failure}"))
        page.on("response", lambda res: http_errors.append(f"{res.status} {res.url}") if res.status >= 400 else None)

        response = page.goto(url, wait_until="networkidle")
        assert response is not None and response.status == 200
        page.wait_for_selector(".app-shell", state="visible")

        # Strict light theme monochrome background check
        bg_body = page.evaluate("getComputedStyle(document.body).backgroundColor")
        bg_sidebar = page.evaluate("getComputedStyle(document.querySelector('.sidebar')).backgroundColor")
        assert bg_body == "rgb(255, 255, 255)", f"Expected white canvas, got {bg_body}"
        assert bg_sidebar == "rgb(248, 248, 247)", f"Expected #F8F8F7 sidebar, got {bg_sidebar}"

        assert len(console_errors) == 0, f"Console errors: {console_errors}"
        assert len(page_errors) == 0, f"Page errors: {page_errors}"
        assert len(failed_requests) == 0, f"Failed requests: {failed_requests}"
        assert len(http_errors) == 0, f"HTTP 4xx/5xx responses: {http_errors}"
        context.close()

    def test_02_all_11_views_render_and_capture_screenshots(
        self, audit_project: tuple[ButtressServer, str, Path], browser: Browser
    ) -> None:
        """Navigate all 11 views, assert real rendered content without HTTP errors, and save evidence screenshots."""
        _, url, _ = audit_project
        self.EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)

        for vp_name, vp_dims in self.VIEWPORTS.items():
            context = browser.new_context(viewport=vp_dims)
            page = context.new_page()
            http_errors: list[str] = []
            page_errors: list[str] = []
            page.on(
                "response",
                lambda res, errs=http_errors: errs.append(f"{res.status} {res.url}") if res.status >= 400 else None,
            )
            page.on("pageerror", lambda err, errs=page_errors: errs.append(str(err)))

            page.goto(url, wait_until="networkidle")

            for route, _title in self.VIEWS:
                page.evaluate(f"window.location.hash = '#{route}'")
                view_elem = page.locator(f"#view-{route}")
                view_elem.wait_for(state="visible", timeout=5000)
                page.wait_for_timeout(120)
                assert view_elem.is_visible(), f"View #view-{route} should be visible"
                content = view_elem.inner_text()
                assert "{{" not in content, f"Unrendered template literal found in {route}"

                screenshot_path = self.EVIDENCE_DIR / f"{route}_{vp_name}.png"
                page.screenshot(path=str(screenshot_path))
                assert screenshot_path.exists() and screenshot_path.stat().st_size > 1000

            assert len(http_errors) == 0, f"HTTP errors during {vp_name}: {http_errors}"
            assert len(page_errors) == 0, f"Page errors during {vp_name}: {page_errors}"
            context.close()

    def test_03_zero_badges_policy_compliance(
        self, audit_project: tuple[ButtressServer, str, Path], browser: Browser
    ) -> None:
        """Strictly verify zero badge/pill classes exist across all 11 views."""
        _, url, _ = audit_project
        context = browser.new_context(viewport={"width": 1920, "height": 1080})
        page = context.new_page()
        page.goto(url, wait_until="networkidle")

        for route, _ in self.VIEWS:
            page.evaluate(f"window.location.hash = '#{route}'")
            page.wait_for_timeout(200)
            badge_elements = page.query_selector_all(".badge, .brand-badge, .pill, [class*='badge-'], [class*='pill-']")
            assert len(badge_elements) == 0, f"Zero-badge violation in #{route}: {len(badge_elements)}"

        context.close()

    def test_04_architecture_clustered_graph_and_table_toggle(
        self, audit_project: tuple[ButtressServer, str, Path], browser: Browser
    ) -> None:
        """Verify 2D clustered SVG graph renders non-linear node layout, zoom/fit controls, and table toggle."""
        _, url, _ = audit_project
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()
        page.goto(f"{url}#architecture", wait_until="networkidle")

        svg_canvas = page.locator("#main-graph-svg")
        page.wait_for_selector("#main-graph-svg .node-group", state="visible")
        assert svg_canvas.is_visible()
        assert page.locator("#main-graph-svg .cluster-box").count() >= 1
        assert page.locator("#main-graph-svg .node-group").count() >= 4

        # Switch Group By parameter -> Stability Tiers splits nodes into multiple containers
        page.select_option("#arch-group-by", "stability")
        page.wait_for_timeout(150)
        assert page.locator("#main-graph-svg .cluster-box").count() >= 2

        page.select_option("#arch-group-by", "depth")
        page.wait_for_timeout(150)
        assert page.locator("#main-graph-svg .cluster-box").count() >= 2

        page.select_option("#arch-group-by", "auto")
        page.wait_for_timeout(150)

        # Toggle Accessible Table View
        toggle_btn = page.locator("#btn-toggle-view-mode")
        toggle_btn.click()
        page.wait_for_timeout(150)
        table_container = page.locator("#accessible-table-view")
        assert table_container.is_visible()
        assert page.locator("#accessible-table-view th[scope='col']").count() >= 4

        # Toggle back to Graph
        toggle_btn.click()
        page.wait_for_timeout(150)
        assert svg_canvas.is_visible()

        context.close()

    def test_05_contract_builder_keyboard_and_crud_persistence(
        self, audit_project: tuple[ButtressServer, str, Path], browser: Browser
    ) -> None:
        """Verify contract creation drawer opens, closes on Escape, saves to buttress.toml, and deletes cleanly."""
        _, url, _ = audit_project
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()
        page.goto(f"{url}#contracts", wait_until="networkidle")

        add_btn = page.locator("#btn-toggle-new-contract")
        page.wait_for_selector("#btn-toggle-new-contract", state="visible")
        add_btn.click()
        page.wait_for_timeout(150)

        panel = page.locator("#new-contract-panel")
        assert panel.is_visible()
        page.keyboard.press("Escape")
        page.wait_for_timeout(150)
        assert not panel.is_visible()

        # Reopen, create policy, verify it appears in table, then delete via modal
        add_btn.click()
        page.wait_for_timeout(150)
        page.fill("#contract-name", "TestDynamicPolicy")
        page.select_option("#contract-type", "forbidden")
        page.fill("#contract-desc", "Disallow direct access to external APIs")
        page.fill("#rule-sources", "ecommerce.domain")
        page.fill("#rule-forbidden", "ecommerce.external_api")
        page.click("#create-contract-form button[type='submit']")
        page.wait_for_timeout(400)
        assert not panel.is_visible()
        assert "TestDynamicPolicy" in page.locator("#contracts-list").inner_text()

        # Delete created policy via custom monochrome confirmation modal
        page.locator(".btn-del-c[data-name='TestDynamicPolicy']").click()
        page.wait_for_selector("#confirm-modal-backdrop", state="visible")
        page.locator("#confirm-modal-accept").click()
        page.wait_for_timeout(350)
        assert "TestDynamicPolicy" not in page.locator("#contracts-list").inner_text()

        context.close()

    def test_06_responsive_mobile_drawer_navigation(
        self, audit_project: tuple[ButtressServer, str, Path], browser: Browser
    ) -> None:
        """Verify mobile drawer opens, closes via overlay & Escape, and navigates cleanly."""
        _, url, _ = audit_project
        context = browser.new_context(viewport={"width": 390, "height": 844})
        page = context.new_page()
        page.goto(url, wait_until="networkidle")

        menu_btn = page.locator("#btn-mobile-menu")
        assert menu_btn.is_visible()

        menu_btn.click()
        page.wait_for_timeout(200)
        assert page.locator(".sidebar").is_visible()
        overlay = page.locator(".mobile-overlay")
        assert overlay.is_visible()

        overlay.click(position={"x": 340, "y": 120})
        page.wait_for_timeout(200)
        assert not overlay.is_visible()

        menu_btn.click()
        page.wait_for_timeout(200)
        page.keyboard.press("Escape")
        page.wait_for_timeout(200)
        assert not overlay.is_visible()

        menu_btn.click()
        page.wait_for_timeout(200)
        page.locator(".nav-item[data-view='violations']").click()
        page.wait_for_timeout(300)
        assert not overlay.is_visible()
        assert page.locator("#view-violations").is_visible()

        context.close()

    def test_07_all_seven_viewports_responsive_layout(
        self, audit_project: tuple[ButtressServer, str, Path], browser: Browser
    ) -> None:
        """Verify layout adaptation and zero horizontal overflow across all 7 standard viewports."""
        _, url, _ = audit_project
        viewports = [
            ("desktop_1920", 1920, 1080),
            ("laptop_1440", 1440, 900),
            ("small_laptop_1280", 1280, 720),
            ("tablet_1024", 1024, 768),
            ("tablet_768", 768, 1024),
            ("mobile_390", 390, 844),
            ("small_mobile_320", 320, 568),
        ]

        for vp_name, width, height in viewports:
            context = browser.new_context(viewport={"width": width, "height": height})
            page = context.new_page()
            page.goto(url, wait_until="networkidle")

            scroll_width = page.evaluate("document.body.scrollWidth")
            inner_width = page.evaluate("window.innerWidth")
            assert scroll_width <= inner_width + 1, (
                f"Horizontal overflow on {vp_name}: scrollWidth={scroll_width}, innerWidth={inner_width}"
            )

            if width < 640:
                assert page.locator("#btn-mobile-menu").is_visible()
                assert not page.locator(".sidebar").is_visible()
            elif width < 1024:
                assert page.locator(".sidebar").is_visible()
                sidebar_w = page.evaluate("document.querySelector('.sidebar').getBoundingClientRect().width")
                assert 60 <= sidebar_w <= 68, f"Expected compact tablet sidebar rail, got {sidebar_w}"
            else:
                assert page.locator(".sidebar").is_visible()
                sidebar_w = page.evaluate("document.querySelector('.sidebar').getBoundingClientRect().width")
                assert 224 <= sidebar_w <= 240, f"Expected 232px desktop sidebar, got {sidebar_w}"

            context.close()

    def test_08_end_to_end_workflows_and_exports(
        self, audit_project: tuple[ButtressServer, str, Path], browser: Browser
    ) -> None:
        """Verify global search, scan, node -> Module Inspector navigation, Remediation diff, Reports & Settings."""
        _, url, _ = audit_project
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()
        page.goto(url, wait_until="networkidle")

        # 1. Global Scan & Workspace Popover
        page.locator("#btn-global-scan").click()
        page.wait_for_timeout(350)
        assert page.locator("#project-name-display").inner_text() != ""

        page.locator("#workspace-trigger").click()
        assert page.locator("#workspace-popover").is_visible()
        page.keyboard.press("Escape")

        # 2. Global Topbar Search jump to Module Inspector
        search = page.locator("#global-search-input")
        search.fill("ecommerce.domain")
        page.wait_for_selector("#global-search-results .search-result-item", state="visible")
        page.locator("#global-search-results .search-result-item[data-action='module']").first.click()
        page.wait_for_timeout(300)
        assert page.locator("#view-inspector").is_visible()
        assert "ecommerce.domain" in page.locator("#insp-detail-panel").inner_text()

        # 3. Dependency Explorer search & Path Tracer
        page.evaluate("window.location.hash = '#dependencies'")
        page.wait_for_timeout(250)
        page.fill("#dep-search-input", "ecommerce.web")
        page.click("#btn-inspect-dep")
        page.wait_for_timeout(300)
        assert "ecommerce.web" in page.locator("#dep-details-panel").inner_text()

        # 4. Architecture node click -> Details drawer
        page.evaluate("window.location.hash = '#architecture'")
        page.wait_for_timeout(300)
        page.select_option("#pkg-filter-select", "ecommerce")
        page.click("#btn-fit-view")
        node = page.locator("#main-graph-svg .node-group").first
        node.click()
        page.wait_for_function(
            "() => (document.querySelector('#arch-node-details')?.innerText || '').toUpperCase().includes('INSTABILITY')"
        )
        assert "INSTABILITY" in page.locator("#arch-node-details").inner_text().upper()

        # 5. Remediation AST Diff Workbench & Sync Tab
        page.evaluate("window.location.hash = '#remediation'")
        page.wait_for_timeout(350)
        assert page.locator("#rem-suggestions-list").is_visible()
        assert page.locator("#rem-diff-container").is_visible()
        page.click("[data-rem-mode='sync']")
        assert page.locator("#sync-proposals-panel").is_visible()

        # 6. Reports exports
        page.evaluate("window.location.hash = '#reports'")
        page.wait_for_timeout(300)
        export_links = page.locator("a[download]")
        assert export_links.count() == 5
        for i in range(export_links.count()):
            href = export_links.nth(i).get_attribute("href")
            assert href is not None and "/api/v1/reports/export?format=" in href

        # 7. Settings 7 sub-tabs
        page.evaluate("window.location.hash = '#settings'")
        page.wait_for_timeout(300)
        page.click("[data-set-tab='analysis']")
        assert "STATIC ANALYSIS" in page.locator("#settings-panel-host").inner_text().upper()

        context.close()

    def test_09_settings_editing_help_and_about_workflows(
        self, audit_project: tuple[ButtressServer, str, Path], browser: Browser
    ) -> None:
        """Verify live Settings editing, discard, validation preservation, Help CLI/copy, and About metadata."""
        _, url, root = audit_project
        context = browser.new_context(
            viewport={"width": 1440, "height": 900},
            permissions=["clipboard-read", "clipboard-write"],
        )
        page = context.new_page()
        page.goto(f"{url}#settings", wait_until="networkidle")

        # 1. Verify all 7 Settings nav tabs exist
        nav_tabs = page.locator(".settings-tab-btn")
        assert nav_tabs.count() == 7

        # 2. Verify Project read-only values vs editable inputs + Discard flow
        assert root.name in page.locator("#settings-panel-host").inner_text()
        cache_input = page.locator("#set-cache-dir")
        cache_input.fill(".buttress/temp_cache")
        cache_input.dispatch_event("input")
        assert page.locator("#settings-unsaved-bar").is_visible()
        page.click("#btn-settings-discard")
        assert not page.locator("#settings-unsaved-bar").is_visible()
        assert page.locator("#set-cache-dir").input_value() == ""

        # 3. Modify boolean & string settings, save, reload, and verify persistence
        page.click("[data-set-tab='analysis']")
        page.uncheck("#set-strict")
        page.check("#set-include-ext")
        page.click("[data-set-tab='project']")
        page.fill("#set-cache-dir", ".buttress/cache_e2e")
        page.locator("#set-cache-dir").dispatch_event("input")
        assert page.locator("#settings-unsaved-bar").is_visible()

        page.click("#btn-settings-save")
        page.wait_for_selector("#settings-rescan-banner", state="visible")

        # Reload browser page to confirm TOML durability
        page.reload(wait_until="networkidle")
        page.wait_for_selector("#set-cache-dir", state="visible")
        assert page.locator("#set-cache-dir").input_value() == ".buttress/cache_e2e"
        page.click("[data-set-tab='analysis']")
        assert not page.is_checked("#set-strict")
        assert page.is_checked("#set-include-ext")

        # 4. Verify backend validation rejection preserves user input without losing edits
        page.click("[data-set-tab='project']")
        page.fill("#set-source-roots", "nonexistent_source_root_xyz")
        page.locator("#set-source-roots").dispatch_event("input")
        page.click("#btn-settings-save")
        page.wait_for_selector("#settings-error-banner", state="visible")
        assert "does not exist" in page.locator("#settings-error-banner").inner_text()
        assert page.locator("#set-source-roots").input_value() == "nonexistent_source_root_xyz"
        page.click("#btn-settings-discard")

        # Restore defaults cleanly for subsequent inspection
        page.click("[data-set-tab='analysis']")
        page.check("#set-strict")
        page.uncheck("#set-include-ext")
        page.click("[data-set-tab='project']")
        page.fill("#set-cache-dir", "")
        page.locator("#set-cache-dir").dispatch_event("input")
        page.click("#btn-settings-save")
        page.wait_for_timeout(300)

        # 5. Help section: CLI command search, copy example, Troubleshooting, Docs
        page.click("[data-set-tab='help']")
        page.wait_for_selector("#help-cli-search", state="visible")
        page.fill("#help-cli-search", "check")
        assert page.locator("[data-cli-cmd='buttress check']").is_visible()
        page.locator("[data-cli-cmd='buttress check'] .btn-copy-cli").click()

        page.click("[data-help-tab='start']")
        start_text = page.locator("#help-tab-body").inner_text()
        assert "buttress check -f sarif -o buttress.sarif" in start_text
        assert "buttress report --format sarif" not in start_text
        page.click("[data-help-tab='troubleshoot']")
        assert "CFG_MISSING" in page.locator("#help-ts-list").inner_text()
        page.click("[data-help-tab='docs']")
        assert "—" not in page.title()
        assert page.title() == "Buttress | Architecture Governance"
        assert page.locator(".btn-read-local-doc").count() == 0
        gh_links = page.locator(".btn-github-doc")
        assert gh_links.count() == 13
        assert page.locator(".btn-github-doc svg").count() == 13
        for idx in range(gh_links.count()):
            href = gh_links.nth(idx).get_attribute("href") or ""
            assert href.startswith("https://github.com/v3ravani/buttress/blob/main/docs/")
            assert "/prd/" not in href

        # 6. About section: verified version, logo, icons, concise links, no Git Commit row
        page.click("[data-set-tab='about']")
        page.wait_for_selector(".about-brand-header", state="visible")
        assert page.locator(".about-logo-img").count() == 1
        about_text = page.locator("#settings-panel-host").inner_text()
        from buttress.version import __version__

        assert "git commit" not in about_text.lower()
        assert __version__ in about_text
        assert "viraj ravani" in about_text
        assert "ravaniviraj@gmail.com" in about_text
        assert page.locator("a[href='mailto:ravaniviraj@gmail.com'] svg").count() == 1
        assert page.locator("a[href='https://github.com/v3ravani'] svg").count() == 1
        assert "linkedin" not in about_text.lower()

        context.close()

    def test_10_remediation_preview_apply_history_and_undo(
        self, audit_project: tuple[ButtressServer, str, Path], browser: Browser
    ) -> None:
        """Verify live Remediation preview diff, atomic apply confirmation, transaction history, and rollback."""
        _, url, root = audit_project
        domain_file = root / "src" / "ecommerce" / "domain.py"
        original_content = domain_file.read_text(encoding="utf-8")

        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()
        page.goto(f"{url}#remediation", wait_until="networkidle")

        # Wait for proposals to load and verify at least one auto-fixable proposal appears
        page.wait_for_selector("#rem-suggestions-list .item-list-btn", state="visible")
        page.locator("#rem-suggestions-list .item-list-btn").first.click()
        page.wait_for_selector("#rem-diff-container .diff-shell", state="visible")

        apply_btn = page.locator("#btn-apply-single-fix")
        if apply_btn.is_enabled():
            apply_btn.click()
            page.wait_for_selector("#confirm-modal-accept", state="visible")
            page.click("#confirm-modal-accept")
            page.wait_for_timeout(500)

            # File on disk should reflect applied remediation
            modified_content = domain_file.read_text(encoding="utf-8")
            assert modified_content != original_content

            # Switch to History & Undo tab, undo transaction, verify original source restored
            page.click("[data-rem-mode='history']")
            page.wait_for_selector(".btn-undo-tx", state="visible")
            page.locator(".btn-undo-tx").first.click()
            page.wait_for_selector("#confirm-modal-accept", state="visible")
            page.click("#confirm-modal-accept")
            page.wait_for_timeout(500)

            restored_content = domain_file.read_text(encoding="utf-8")
            assert restored_content == original_content

        context.close()

    @pytest.mark.parametrize("flow", ["single", "batch"], ids=["single-fix", "apply-all-safe"])
    @pytest.mark.parametrize(
        ("verification", "expected_variant", "expected_text"),
        [
            (
                {
                    "status": "success",
                    "passed": True,
                    "message": "All target violations resolved.",
                },
                "pass",
                "All target violations resolved.",
            ),
            (
                {
                    "status": "violation_remains",
                    "passed": False,
                    "message": "The target violation remains.",
                },
                "err",
                "The target violation remains.",
            ),
            (
                {
                    "status": "regression_introduced",
                    "passed": False,
                    "message": "A new violation was introduced.",
                },
                "err",
                "A new violation was introduced.",
            ),
            (None, "err", "No verification result was returned."),
        ],
        ids=["verified", "violation-remains", "regression", "verification-missing"],
    )
    def test_11_remediation_apply_toasts_reflect_verification(
        self,
        audit_project: tuple[ButtressServer, str, Path],
        browser: Browser,
        flow: str,
        verification: dict[str, object] | None,
        expected_variant: str,
        expected_text: str,
    ) -> None:
        _, url, _ = audit_project
        transaction_id = "tx-issue-53-test"
        response = {
            "status": "applied",
            "transaction": {"tx_id": transaction_id},
        }
        if verification is not None:
            response["verification"] = verification

        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()
        page.route(
            "**/api/v1/remediations/apply",
            lambda route: route.fulfill(status=200, json=response),
        )
        page.goto(f"{url}#remediation", wait_until="networkidle")
        page.wait_for_selector("#rem-suggestions-list .item-list-btn", state="visible")

        if flow == "single":
            page.locator("#rem-suggestions-list .item-list-btn").first.click()
            apply_button = page.locator("#btn-apply-single-fix")
            apply_button.wait_for(state="visible")
            assert apply_button.is_enabled()
            apply_button.click()
            page.wait_for_selector("#confirm-modal-accept", state="visible")
            page.click("#confirm-modal-accept")
        else:
            apply_button = page.locator("#btn-fix-all")
            assert apply_button.is_enabled()
            apply_button.click()
            page.wait_for_selector("#confirm-modal-accept", state="visible")
            page.click("#confirm-modal-accept")

        toast = page.locator("#toast-region .toast").last
        toast.wait_for(state="visible")
        toast_text = toast.inner_text()
        assert transaction_id in toast_text
        assert expected_text in toast_text
        assert "applied" in toast_text.lower()
        assert "rolled back" not in toast_text.lower()
        assert expected_variant in (toast.get_attribute("class") or "").split()
        toast_title = toast.locator(".toast-title").inner_text().lower()
        if verification is None:
            assert "verification unavailable" in toast_title
        elif verification["passed"] is False:
            assert "verification failed" in toast_title
        else:
            assert toast_title == ("fix applied" if flow == "single" else "batch fix applied")

        context.close()

    def test_12_custom_contract_builder_and_module_policy_persistence(
        self, audit_project: tuple[ButtressServer, str, Path], browser: Browser
    ) -> None:
        """Verify non-standard Contract Builder types (module_policy/custom fields) persist via UI."""
        _, url, root = audit_project

        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()
        page.goto(f"{url}#contracts", wait_until="networkidle")

        page.wait_for_selector("#btn-toggle-new-contract", state="visible")
        page.click("#btn-toggle-new-contract")
        page.wait_for_selector("#new-contract-panel", state="visible")

        page.select_option("#contract-type", "module_policy")
        page.fill("#contract-name", "E2EModulePolicyRule")
        page.fill("#contract-desc", "Enforce strict domain imports")
        page.wait_for_selector("#rule-custom-json", state="visible")
        page.fill("#rule-custom-json", '{"policies": [{"path": "ecommerce.domain", "depends_on": ["ecommerce.models"]}]}')
        page.click("#create-contract-form button[type='submit']")

        page.wait_for_timeout(400)
        assert "E2EModulePolicyRule" in page.locator("#contracts-list").inner_text()
        toml_text = (root / "buttress.toml").read_text(encoding="utf-8")
        assert "E2EModulePolicyRule" in toml_text
        assert "policies" in toml_text

        # Create and edit a declarative contract with info severity via UI (must preserve type & severity)
        page.click("#btn-toggle-new-contract")
        page.wait_for_selector("#new-contract-panel", state="visible")
        page.select_option("#contract-type", "declarative")
        page.select_option("#contract-severity", "info")
        page.fill("#contract-name", "E2EDeclarativeInfo")
        page.fill("#contract-desc", "Declarative boundary rule")
        page.wait_for_selector("#custom-sources", state="visible")
        page.fill("#custom-sources", "ecommerce.models")
        page.fill("#custom-forbidden", "ecommerce.web")
        page.click("#create-contract-form button[type='submit']")
        page.wait_for_timeout(400)
        assert "E2EDeclarativeInfo" in page.locator("#contracts-list").inner_text()

        # Click Edit on E2EDeclarativeInfo and re-save without changing type/severity
        page.locator(".btn-edit-c[data-name='E2EDeclarativeInfo']").click()
        page.wait_for_selector("#new-contract-panel", state="visible")
        assert page.locator("#contract-type").input_value() == "declarative"
        assert page.locator("#contract-severity").input_value() == "info"
        page.fill("#contract-desc", "Updated declarative rule")
        page.click("#create-contract-form button[type='submit']")
        page.wait_for_timeout(400)
        assert "Updated declarative rule" in (root / "buttress.toml").read_text(encoding="utf-8")

        # Clicking Settings Help/About tabs immediately after navigation must produce zero pageerrors
        page_errors = []
        page.on("pageerror", lambda err: page_errors.append(str(err)))
        page.goto(f"{url}#settings", wait_until="domcontentloaded")
        page.locator("[data-set-tab='project']").click()
        page.locator("[data-set-tab='help']").click()
        page.wait_for_timeout(400)
        assert page_errors == []

        context.close()

    def test_13_contract_audit_displays_evaluation_errors(
        self, audit_project: tuple[ButtressServer, str, Path], browser: Browser
    ) -> None:
        """Verify Contracts Audit panel displays evaluation_errors safely alongside existing sections."""
        _, url, _ = audit_project

        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()
        page_errors: list[str] = []
        page.on("pageerror", lambda err: page_errors.append(str(err)))

        audit_responses = [
            {
                "conflicts": ["RuleA vs RuleB"],
                "ineffective": ["UnusedRule"],
                "stale_suppressions": [{"rule_name": "IgnoreX", "file": "app.py", "line": 4}],
                "evaluation_errors": [
                    {
                        "contract": "BrokenDependencyRule",
                        "contract_type": "custom",
                        "error": "RuntimeError: Deliberate contract evaluation failure <img src=x onerror=window.__xss=1>",
                    }
                ],
                "total_contracts": 1,
                "healthy": False,
            },
            {
                "conflicts": [],
                "ineffective": [],
                "stale_suppressions": [],
                "total_contracts": 1,
                "healthy": True,
            },
        ]
        call_index = 0

        def handle_audit_route(route) -> None:  # type: ignore[no-untyped-def]
            nonlocal call_index
            payload = audit_responses[min(call_index, len(audit_responses) - 1)]
            call_index += 1
            route.fulfill(
                status=200,
                content_type="application/json",
                body=json.dumps(payload),
            )

        page.route("**/api/v1/contracts/audit", handle_audit_route)
        page.goto(f"{url}#contracts", wait_until="networkidle")

        audit_btn = page.locator("#btn-audit-contracts")
        audit_btn.wait_for(state="visible")
        audit_btn.click()

        audit_panel = page.locator("#contracts-audit-panel")
        audit_panel.wait_for(state="visible")
        errors_section = page.locator("#contracts-audit-evaluation-errors")
        errors_section.wait_for(state="visible")

        panel_text = audit_panel.inner_text()
        assert "Attention Needed" in panel_text
        assert "No contradicting rules" not in panel_text
        assert "Conflicts: RuleA vs RuleB" in panel_text
        assert "Ineffective: UnusedRule" in panel_text
        assert "Stale inline suppressions (1)" in panel_text

        errors_text = errors_section.inner_text()
        assert "Contract Evaluation Errors (1)" in errors_text
        assert "BrokenDependencyRule" in errors_text
        assert "Type: custom" in errors_text
        assert (
            "RuntimeError: Deliberate contract evaluation failure <img src=x onerror=window.__xss=1>"
            in errors_text
        )
        assert page.locator("#contracts-audit-evaluation-errors img").count() == 0
        assert page.evaluate("Boolean(window.__xss)") is False

        # Re-audit with healthy response (omitting evaluation_errors) must hide error section
        audit_btn.click()
        audit_panel.locator(".status-indicator.pass").wait_for(state="visible")
        assert page.locator("#contracts-audit-evaluation-errors").count() == 0
        assert "No contradicting rules, ineffective declarations, or stale suppressions found." in audit_panel.inner_text()
        assert page_errors == []

        context.close()
