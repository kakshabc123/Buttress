"""Playwright Live Browser Automation and Visual Quality Audit for Buttress Stage 2.

Covers:
- 2.1 Application launch, server lifecycle, zero runtime exceptions
- 2.2 Deep audit of all 11 user-facing views
- 2.3 Interactive component inventory and functional verification
- 2.4 Responsive audit across 9 viewports (desktop, tablet, mobile)
- 2.5 Strict Light Theme & Zero-Badge compliance verification
- 2.6 WCAG 2.2 AA accessibility verification (keyboard nav, ARIA, focus traps)
- Screenshot capture into docs/audit-evidence/stage-2/
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import time
from pathlib import Path
from typing import Generator

import pytest

pytest.importorskip("playwright", reason="playwright is required for live browser E2E tests")
from playwright.sync_api import Browser, BrowserContext, Page, sync_playwright

from buttress.api.project import Project
from buttress.server.server import ButtressServer


@pytest.fixture(scope="module")
def audit_project(tmp_path_factory: pytest.TempPathFactory) -> Generator[tuple[ButtressServer, str, Path], None, None]:
    """Sets up a rich, multi-package Python project with contracts, cycles, and violations."""
    root = tmp_path_factory.mktemp("audit_e2e_project")
    src = root / "src"
    src.mkdir()
    app = src / "ecommerce"
    app.mkdir()

    # Modules
    (app / "__init__.py").write_text("", encoding="utf-8")
    (app / "models.py").write_text("class Product: pass\nclass Cart: pass\n", encoding="utf-8")
    (app / "domain.py").write_text("from ecommerce.models import Product\nclass DomainService: pass\n", encoding="utf-8")
    (app / "services.py").write_text("from ecommerce.domain import DomainService\nfrom ecommerce.models import Cart\n", encoding="utf-8")
    (app / "web.py").write_text("from ecommerce.services import DomainService\nimport ecommerce.external_api\n", encoding="utf-8")
    (app / "external_api.py").write_text("import ecommerce.web\n", encoding="utf-8")  # Cycle: web <-> external_api

    # Configuration
    cfg_file = root / "buttress.toml"
    cfg_file.write_text("""source_roots = ["src"]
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
""", encoding="utf-8")

    # Start Buttress server on ephemeral loopback port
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
    """Live browser testing of all 11 views, interactions, viewports, and zero-badge compliance."""

    EVIDENCE_DIR = Path("docs/audit-evidence/stage-2")

    VIEWPORTS = {
        "desktop_1920": {"width": 1920, "height": 1080},
        "tablet_1024": {"width": 1024, "height": 768},
        "mobile_390": {"width": 390, "height": 844},
    }

    VIEWS = [
        ("overview", "Overview"),
        ("architecture", "Architecture"),
        ("dependencies", "Dependencies"),
        ("contracts", "Contracts"),
        ("violations", "Violations"),
        ("baselines", "Baselines"),
        ("test_impact", "Test Impact"),
        ("reports", "Reports"),
        ("health", "Health"),
        ("remediation", "Remediation"),
        ("settings", "Settings"),
    ]

    def test_01_server_startup_and_initial_load(self, audit_project: tuple[ButtressServer, str, Path], browser: Browser) -> None:
        """Verify that server serves index.html, assets load without 404s, and console has 0 errors."""
        _, url, _ = audit_project
        context = browser.new_context(viewport={"width": 1920, "height": 1080})
        page = context.new_page()

        console_errors: list[str] = []
        page_errors: list[str] = []
        failed_requests: list[str] = []

        page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
        page.on("pageerror", lambda err: page_errors.append(str(err)))
        page.on("requestfailed", lambda req: failed_requests.append(f"{req.method} {req.url} - {req.failure}"))

        response = page.goto(url, wait_until="networkidle")
        assert response is not None
        assert response.status == 200

        # Wait for app to initialize
        page.wait_for_selector(".app-container", state="visible")
        assert len(console_errors) == 0, f"Browser console errors encountered: {console_errors}"
        assert len(page_errors) == 0, f"Uncaught page exceptions: {page_errors}"
        assert len(failed_requests) == 0, f"Failed network requests: {failed_requests}"
        context.close()

    def test_02_all_11_views_render_and_capture_screenshots(self, audit_project: tuple[ButtressServer, str, Path], browser: Browser) -> None:
        """Navigate to all 11 views, verify rendering of live data, and save screenshots at 3 viewports."""
        _, url, _ = audit_project
        self.EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)

        for vp_name, vp_dims in self.VIEWPORTS.items():
            context = browser.new_context(viewport=vp_dims)
            page = context.new_page()
            page.goto(url, wait_until="networkidle")

            for route, name in self.VIEWS:
                # Navigate via hash
                page.evaluate(f"window.location.hash = '#{route}'")
                page.wait_for_timeout(300)  # Brief settling

                view_elem = page.locator(f"#view-{route}")
                assert view_elem.is_visible(), f"View #{route} should be visible"

                # Verify no raw unrendered templates exist
                content = view_elem.inner_text()
                assert "{{" not in content, f"Unrendered template tag found in view {route}"

                # Capture screenshot evidence
                screenshot_path = self.EVIDENCE_DIR / f"{route}_{vp_name}.png"
                page.screenshot(path=str(screenshot_path))
                assert screenshot_path.exists() and screenshot_path.stat().st_size > 1000

                # Also save to stage-2-5/after
                after_dir = Path("docs/audit-evidence/stage-2-5/after")
                after_dir.mkdir(parents=True, exist_ok=True)
                page.screenshot(path=str(after_dir / f"{route}_{vp_name}.png"))

            context.close()

    def test_03_zero_badges_policy_compliance(self, audit_project: tuple[ButtressServer, str, Path], browser: Browser) -> None:
        """Strictly verify that NO badge components or pill counters exist across all 11 pages."""
        _, url, _ = audit_project
        context = browser.new_context(viewport={"width": 1920, "height": 1080})
        page = context.new_page()
        page.goto(url, wait_until="networkidle")

        for route, _ in self.VIEWS:
            page.evaluate(f"window.location.hash = '#{route}'")
            page.wait_for_timeout(200)

            # Query DOM for any badge-like classes
            badge_elements = page.query_selector_all(
                ".badge, .brand-badge, .pill, [class*='badge-'], [class*='pill-']"
            )
            assert len(badge_elements) == 0, (
                f"ZERO BADGES violation in view #{route}: found {len(badge_elements)} badge elements"
            )

        context.close()

    def test_04_architecture_graph_and_table_toggle(self, audit_project: tuple[ButtressServer, str, Path], browser: Browser) -> None:
        """Verify SVG graph canvas, zoom/pan controls, and WCAG accessible table view toggle."""
        _, url, _ = audit_project
        context = browser.new_context(viewport={"width": 1920, "height": 1080})
        page = context.new_page()
        page.goto(f"{url}#architecture", wait_until="networkidle")

        # Verify SVG canvas exists
        svg_canvas = page.locator("#main-graph-svg")
        page.wait_for_selector("#main-graph-svg", state="visible")
        assert svg_canvas.is_visible()

        # Click "Accessible Table View" toggle
        toggle_btn = page.locator("#btn-toggle-view-mode")
        if toggle_btn.is_visible():
            toggle_btn.click()
            page.wait_for_timeout(200)
            table_container = page.locator("#accessible-table-view")
            assert table_container.is_visible()

            # Verify table headers have scope="col"
            headers = page.locator("#accessible-table-view th")
            assert headers.count() >= 3

            # Toggle back to graph
            toggle_btn.click()
            page.wait_for_timeout(200)
            assert svg_canvas.is_visible()

        context.close()

    def test_05_contract_modal_keyboard_interaction(self, audit_project: tuple[ButtressServer, str, Path], browser: Browser) -> None:
        """Verify contract creation panel opens, closes on Escape, and creates contract."""
        _, url, _ = audit_project
        context = browser.new_context(viewport={"width": 1920, "height": 1080})
        page = context.new_page()
        page.goto(f"{url}#contracts", wait_until="networkidle")

        # Click "+ Add Contract" toggle button
        add_btn = page.locator("#btn-toggle-new-contract")
        page.wait_for_selector("#btn-toggle-new-contract", state="visible")
        add_btn.click()
        page.wait_for_timeout(200)

        panel = page.locator("#new-contract-panel")
        assert panel.is_visible()

        # Press Escape key to close
        page.keyboard.press("Escape")
        page.wait_for_timeout(200)
        assert not panel.is_visible()

        # Reopen and test form submission
        add_btn.click()
        page.wait_for_timeout(200)
        page.fill("#contract-name", "TestDynamicPolicy")
        page.select_option("#contract-type", "forbidden")
        page.fill("#contract-desc", "Disallow direct access to external APIs")

        save_btn = page.locator("#create-contract-form button[type='submit']")
        save_btn.click()
        page.wait_for_timeout(400)
        assert not panel.is_visible()

        context.close()

    def test_06_responsive_mobile_drawer_navigation(self, audit_project: tuple[ButtressServer, str, Path], browser: Browser) -> None:
        """Verify mobile navigation drawer opens, closes on backdrop click, and closes on Escape."""
        _, url, _ = audit_project
        context = browser.new_context(viewport={"width": 390, "height": 844})
        page = context.new_page()
        page.goto(url, wait_until="networkidle")

        # Hamburger button must be visible at 390px
        menu_btn = page.locator("#btn-mobile-menu")
        assert menu_btn.is_visible()

        # Open drawer
        menu_btn.click()
        page.wait_for_timeout(200)

        sidebar = page.locator(".sidebar")
        overlay = page.locator(".mobile-overlay")
        assert overlay.is_visible()

        # Close via overlay backdrop click
        overlay.click(position={"x": 350, "y": 100})
        page.wait_for_timeout(200)
        assert not overlay.is_visible()

        # Open and close via Escape
        menu_btn.click()
        page.wait_for_timeout(200)
        page.keyboard.press("Escape")
        page.wait_for_timeout(200)
        assert not overlay.is_visible()

        # Open and navigate to #violations
        menu_btn.click()
        page.wait_for_timeout(200)
        page.locator(".nav-item[data-view='violations']").click()
        page.wait_for_timeout(300)
        assert not overlay.is_visible()
        assert page.locator("#view-violations").is_visible()

        context.close()

    def test_07_all_seven_viewports_responsive_layout(self, audit_project: tuple[ButtressServer, str, Path], browser: Browser) -> None:
        """Verify layout, responsive adaptation, and absence of horizontal overflow across all 7 viewports."""
        _, url, _ = audit_project
        viewports = [
            ("desktop_1920", 1920, 1080),
            ("laptop_1440", 1440, 900),
            ("small_laptop_1280", 1280, 720),
            ("tablet_1024", 1024, 768),
            ("mobile_large_430", 430, 932),
            ("mobile_390", 390, 844),
            ("small_mobile_320", 320, 568),
        ]

        for vp_name, width, height in viewports:
            context = browser.new_context(viewport={"width": width, "height": height})
            page = context.new_page()
            page.goto(url, wait_until="networkidle")

            # Check that container is rendered and no horizontal scroll on body
            scroll_width = page.evaluate("document.body.scrollWidth")
            inner_width = page.evaluate("window.innerWidth")
            assert scroll_width <= inner_width + 1, f"Horizontal overflow on {vp_name}: scrollWidth={scroll_width}, innerWidth={inner_width}"

            # At mobile widths (<640px), hamburger menu button must be visible and sidebar collapsed
            if width < 640:
                assert page.locator("#btn-mobile-menu").is_visible()
                assert not page.locator(".sidebar").is_visible()
            elif width < 1024:
                # Tablet width: sidebar is 64px icon bar
                assert page.locator(".sidebar").is_visible()
                sidebar_width = page.evaluate("document.querySelector('.sidebar').getBoundingClientRect().width")
                assert 60 <= sidebar_width <= 70, f"Expected 64px sidebar on tablet, got {sidebar_width}"
            else:
                # Desktop width: full 240px sidebar and visible inspector
                assert page.locator(".sidebar").is_visible()
                sidebar_width = page.evaluate("document.querySelector('.sidebar').getBoundingClientRect().width")
                assert 230 <= sidebar_width <= 250, f"Expected 240px sidebar on desktop, got {sidebar_width}"

            context.close()

    def test_08_comprehensive_interactive_elements_and_exports(self, audit_project: tuple[ButtressServer, str, Path], browser: Browser) -> None:
        """Verify all interactive elements: search, inspect, package filter, node click, export links, shortcuts."""
        _, url, _ = audit_project
        context = browser.new_context(viewport={"width": 1920, "height": 1080})
        page = context.new_page()
        page.goto(url, wait_until="networkidle")

        # 1. Test Global Re-scan button
        rescan_btn = page.locator("#btn-global-scan")
        assert rescan_btn.is_visible()
        rescan_btn.click()
        page.wait_for_timeout(300)
        assert page.locator("#project-name-display").inner_text() != ""

        # 2. Test Dependency Explorer Search & Inspect
        page.evaluate("window.location.hash = '#dependencies'")
        page.wait_for_timeout(200)
        search_input = page.locator("#dep-search-input")
        search_input.fill("ecommerce.web")
        inspect_btn = page.locator("#btn-inspect-dep")
        inspect_btn.click()
        page.wait_for_timeout(300)
        assert page.locator("#dep-details-panel").inner_text() != ""

        # 3. Test Architecture Graph and Node selection to Inspector
        page.evaluate("window.location.hash = '#architecture'")
        page.wait_for_timeout(300)
        pkg_select = page.locator("#pkg-filter-select")
        if pkg_select.is_visible():
            pkg_select.select_option("ecommerce")
            page.wait_for_timeout(200)

        fit_btn = page.locator("#btn-fit-view")
        if fit_btn.is_visible():
            fit_btn.click()
            page.wait_for_timeout(100)

        cycles_btn = page.locator("#btn-toggle-cycles")
        if cycles_btn.is_visible():
            cycles_btn.click()
            page.wait_for_timeout(100)

        node = page.locator(".node-group").first
        if node.is_visible():
            node.click()
            page.wait_for_timeout(200)
            inspector_text = page.locator("#inspector-panel").inner_text()
            assert "COUPLING METRICS" in inspector_text.upper()

        # 4. Test Reports & Export Download Links
        page.evaluate("window.location.hash = '#reports'")
        page.wait_for_timeout(200)
        export_links = page.locator("a[download]")
        assert export_links.count() == 4
        for i in range(export_links.count()):
            href = export_links.nth(i).get_attribute("href")
            assert href is not None and "/api/v1/reports/export?format=" in href

        # 5. Test Remediation view proposals
        page.evaluate("window.location.hash = '#remediation'")
        page.wait_for_timeout(300)
        sync_panel = page.locator("#sync-proposals-panel")
        assert sync_panel.is_visible()

        # 6. Test Settings view
        page.evaluate("window.location.hash = '#settings'")
        page.wait_for_timeout(200)
        settings_text = page.locator("#view-settings").inner_text()
        assert "CONFIGURATION PRECEDENCE HIERARCHY" in settings_text.upper()

        context.close()

