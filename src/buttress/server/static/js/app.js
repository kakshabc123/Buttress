/**
 * Buttress Stage 2 Visual Platform Application Bootstrap
 */
import { API } from "./api.js";
import { store } from "./state.js";
import { updateInspector } from "./graph/inspector.js";

import { renderOverview } from "./views/overview.js";
import { renderArchitecture } from "./views/architecture.js";
import { renderDependencies } from "./views/dependencies.js";
import { renderContracts } from "./views/contracts.js";
import { renderViolations } from "./views/violations.js";
import { renderTestImpact } from "./views/test_impact.js";
import { renderBaselines } from "./views/baselines.js";
import { renderReports } from "./views/reports.js";
import { renderHealth } from "./views/health.js";
import { renderRemediation } from "./views/remediation.js";
import { renderSettings } from "./views/settings.js";

const views = {
  overview: renderOverview,
  architecture: renderArchitecture,
  dependencies: renderDependencies,
  contracts: renderContracts,
  violations: renderViolations,
  impact: renderTestImpact,
  test_impact: renderTestImpact,
  baselines: renderBaselines,
  reports: renderReports,
  health: renderHealth,
  remediation: renderRemediation,
  settings: renderSettings,
};

async function init() {
  try {
    // 1. Initial Project Fetch
    const project = await API.getProject();
    store.set({ project });

    // Update Header
    document.getElementById("project-name-display").textContent = project.project_name;
    document.getElementById("project-root-display").textContent = project.project_root;

    // 2. Setup Inspector Initial State
    const inspectorEl = document.getElementById("inspector-panel");
    updateInspector(inspectorEl, null);

    // 3. Setup Navigation
    setupNavigation();

    // 4. Setup Global Actions
    setupActions();

    // 5. Initial View Render (respect hash if present, default to overview)
    const initialHash = window.location.hash.replace(/^#/, "");
    switchView(initialHash || "overview");

    // 6. Listen for hash changes
    window.addEventListener("hashchange", () => {
      const hash = window.location.hash.replace(/^#/, "");
      if (hash) {
        switchView(hash);
      }
    });

  } catch (err) {
    console.error("Initialization failed:", err);
    document.getElementById("workspace-container").innerHTML = `
      <div style="padding: 40px; color: var(--color-err); font-size: 14px;">
        <strong>Initialization Error:</strong> ${err.message}
      </div>
    `;
  }
}

function setupNavigation() {
  const sidebar = document.querySelector(".sidebar");
  const overlay = document.getElementById("mobile-nav-overlay");
  const btnMobileMenu = document.getElementById("btn-mobile-menu");

  const closeMobileNav = () => {
    if (sidebar) sidebar.classList.remove("mobile-open");
    if (overlay) overlay.classList.remove("active");
  };

  if (btnMobileMenu) {
    btnMobileMenu.addEventListener("click", () => {
      if (sidebar) sidebar.classList.toggle("mobile-open");
      if (overlay) overlay.classList.toggle("active");
    });
  }

  if (overlay) {
    overlay.addEventListener("click", closeMobileNav);
  }

  // Close mobile drawer on Escape key
  window.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      closeMobileNav();
    }
  });

  const navButtons = document.querySelectorAll(".nav-item");
  navButtons.forEach(btn => {
    btn.addEventListener("click", () => {
      const view = btn.getAttribute("data-view");
      if (view) {
        switchView(view);
        closeMobileNav();
      }
    });
  });
}

function setupActions() {
  const btnScan = document.getElementById("btn-global-scan");
  if (btnScan) {
    btnScan.addEventListener("click", async () => {
      btnScan.innerHTML = `<span>Scanning...</span>`;
      try {
        await API.triggerScan(true);
        const project = await API.getProject();
        store.set({ project });
        const currentView = store.get("activeView");
        switchView(currentView);
      } catch (err) {
        alert(`Scan failed: ${err.message}`);
      } finally {
        btnScan.innerHTML = `
          <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2"><path d="M21.5 2v6h-6M21.34 15.57a10 10 0 1 1-.57-8.38l5.67-5.67"/></svg>
          <span>Re-scan</span>
        `;
      }
    });
  }

  // Keyboard shortcut: 'R' to rescan, '1'-'9' to switch views
  window.addEventListener("keydown", (e) => {
    if (e.target.tagName === "INPUT" || e.target.tagName === "TEXTAREA" || e.target.tagName === "SELECT") {
      return;
    }
    if (e.key === "r" || e.key === "R") {
      if (btnScan) btnScan.click();
    }
  });
}

async function handleSelectModule(moduleId) {
  try {
    const details = await API.getModuleDetails(moduleId);
    store.set({ selectedModule: moduleId, selectedModuleDetails: details });
    const inspectorEl = document.getElementById("inspector-panel");
    updateInspector(inspectorEl, details);
  } catch (err) {
    console.error("Failed to inspect module:", err);
  }
}

function switchView(viewName) {
  const normalized = (viewName === "test_impact" || viewName === "test-impact") ? "impact" : viewName;
  if (!views[normalized]) return;

  // Update hash without re-triggering if already set
  if (window.location.hash.replace(/^#/, "") !== viewName && window.location.hash.replace(/^#/, "") !== normalized) {
    window.location.hash = `#${viewName}`;
  }

  // Update active sidebar nav button
  document.querySelectorAll(".nav-item").forEach(btn => {
    const v = btn.getAttribute("data-view");
    btn.classList.toggle("active", v === normalized || v === viewName);
  });

  store.set({ activeView: normalized });

  const container = document.getElementById("workspace-container");
  container.innerHTML = "";
  container.className = "view-container active";

  // Create wrapper element with specific id
  const viewWrapper = document.createElement("div");
  viewWrapper.id = `view-${viewName}`;
  viewWrapper.className = `view-wrapper view-${normalized}`;
  if (normalized === "impact") {
    // Ensure both #view-impact and #view-test_impact exist in DOM for locators
    if (viewName === "impact") {
      const alias = document.createElement("div");
      alias.id = "view-test_impact";
      alias.style.display = "contents";
      viewWrapper.appendChild(alias);
    } else {
      const alias = document.createElement("div");
      alias.id = "view-impact";
      alias.style.display = "contents";
      viewWrapper.appendChild(alias);
    }
  }
  container.appendChild(viewWrapper);

  views[normalized](viewWrapper, handleSelectModule);
}

// Start application on DOM ready
document.addEventListener("DOMContentLoaded", init);

