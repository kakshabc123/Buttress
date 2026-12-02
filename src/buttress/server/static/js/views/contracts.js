/**
 * Contracts & Policies View — Monochrome Governance Catalog, Category Tabs, Health Audit & Rule Builder.
 */
import { API } from "../core/api.js";
import { store } from "../core/state.js";
import { emptyStateHtml, escapeHtml, openConfirmModal, severityDotHtml, showToast } from "../core/dom.js";

const BUILTIN_TYPES = new Set([
  "forbidden",
  "layers",
  "independence",
  "protected",
  "acyclic_siblings",
  "module_policy",
  "public_interface",
]);

function summarizeContract(c) {
  if (c.type === "custom" || c.type === "declarative") {
    const cap = c.capability || "forbidden_dependencies";
    if (cap === "forbidden_dependencies") {
      return `${(c.source_modules || []).join(", ") || c.source_pattern || "*"} x ${(c.forbidden_modules || []).join(", ") || c.forbidden_pattern || "*"}`;
    }
    if (cap === "allowed_dependencies") {
      return `${(c.source_modules || []).join(", ") || "*"} -> [${(c.allowed_targets || []).join(", ")}]`;
    }
    if (cap === "max_dependency_limit") {
      return `${c.module_pattern || "*"} | ${c.metric || "efferent"} <= ${c.max_count ?? 5}`;
    }
    if (cap === "naming_convention") {
      return `${c.module_pattern || "*"} naming rule`;
    }
    if (cap === "module_ownership") {
      return `${Object.keys(c.ownership_map || {}).length} team boundaries`;
    }
    return `restricted: ${(c.restricted_targets || []).join(", ") || "custom"}`;
  }
  if (c.type === "layers") {
    if (c.dimensions) {
      const dimCount = Array.isArray(c.dimensions) ? c.dimensions.length : Object.keys(c.dimensions).length;
      return `${dimCount} dimension(s)${c.layers ? ` + ${c.layers.length} layers` : ""}`;
    }
    return `layers: ${(c.layers || []).map((l) => (Array.isArray(l) ? `[${l.join(", ")}]` : l)).join(" > ")}`;
  }
  if (c.type === "forbidden") return `${(c.source_modules || []).join(", ") || "*"} -> ${(c.forbidden_modules || []).join(", ")}`;
  if (c.type === "independence") return `independent: ${(c.modules || []).join(", ")}`;
  if (c.type === "protected") return `protected: ${(c.packages || []).join(", ")}`;
  if (c.type === "acyclic_siblings") return `acyclic: ${c.parent_package || "*"}`;
  if (c.type === "public_interface") return `${c.module_path || "*"} exports`;
  return c.description || c.type;
}

export async function renderContracts(container, { isStale, onCleanup }) {
  container.innerHTML = `
    <div class="page-header-bar">
      <div>
        <h1 class="page-title">Contracts &amp; Policies</h1>
        <p class="page-subtitle">Enforced architectural boundaries, layer hierarchies, declarative rules, and plugins stored in buttress.toml.</p>
      </div>
      <div class="page-actions">
        <button id="btn-audit-contracts" class="btn btn-secondary btn-sm" type="button">Audit Rules</button>
        <button id="btn-toggle-new-contract" class="btn btn-secondary btn-sm" type="button">+ New Contract</button>
        <button id="btn-run-check" class="btn btn-primary btn-sm" type="button">Run Check</button>
      </div>
    </div>

    <div id="contracts-audit-panel" style="display:none;"></div>

    <!-- Contract Editor Panel -->
    <div id="new-contract-panel" class="panel" style="display:none;">
      <div class="panel-header">
        <span class="panel-title" id="editor-title">Create Architectural Contract</span>
        <button id="btn-cancel-new-contract" class="btn btn-secondary btn-sm" type="button">Close</button>
      </div>
      <form id="create-contract-form" class="panel-body" style="display:flex; flex-direction:column; gap:14px;">
        <input type="hidden" id="is-editing" value="false">
        <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(210px, 1fr)); gap:12px;">
          <div>
            <label for="contract-name" style="display:block; font-size:11px; font-weight:600; color:var(--text-muted); margin-bottom:4px;">Contract Name</label>
            <input id="contract-name" class="input mono" type="text" style="width:100%;" placeholder="e.g. ServicesLayering" required>
          </div>
          <div>
            <label for="contract-type" style="display:block; font-size:11px; font-weight:600; color:var(--text-muted); margin-bottom:4px;">Contract Type</label>
            <select id="contract-type" class="select" style="width:100%;">
              <option value="forbidden">forbidden</option>
              <option value="layers">layers</option>
              <option value="independence">independence</option>
              <option value="protected">protected</option>
              <option value="acyclic_siblings">acyclic_siblings</option>
              <option value="public_interface">public_interface</option>
              <option value="custom" selected>custom (Declarative)</option>
              <option value="declarative">declarative (Declarative)</option>
            </select>
          </div>
          <div>
            <label for="contract-severity" style="display:block; font-size:11px; font-weight:600; color:var(--text-muted); margin-bottom:4px;">Severity</label>
            <select id="contract-severity" class="select" style="width:100%;">
              <option value="error">Error</option>
              <option value="warning">Warning</option>
              <option value="info">Info</option>
              <option value="hint">Hint</option>
            </select>
          </div>
        </div>

        <div>
          <label for="contract-desc" style="display:block; font-size:11px; font-weight:600; color:var(--text-muted); margin-bottom:4px;">Description</label>
          <input id="contract-desc" class="input" type="text" style="width:100%;" placeholder="Architectural rationale…">
        </div>

        <div id="dynamic-rule-fields" class="panel-surface panel-body"></div>

        <div style="display:flex; justify-content:flex-end; gap:8px;">
          <button id="btn-cancel-contract-bottom" class="btn btn-secondary btn-sm" type="button">Cancel</button>
          <button id="btn-save-contract" class="btn btn-primary btn-sm" type="submit">Save to buttress.toml</button>
        </div>
      </form>
    </div>

    <div class="panel">
      <div class="filter-toolbar">
        <div class="tab-bar" role="tablist" aria-label="Contract classification">
          <button class="tab-btn active" data-contract-tab="all" type="button">All</button>
          <button class="tab-btn" data-contract-tab="builtin" type="button">Built-in</button>
          <button class="tab-btn" data-contract-tab="custom" type="button">Custom</button>
          <button class="tab-btn" data-contract-tab="plugins" type="button">Plugins</button>
        </div>
        <input id="contract-search-input" class="input input-sm" type="search" placeholder="Filter contracts…" style="width:210px;">
      </div>
      <div id="contracts-list">
        <div class="panel-body text-muted">Loading contracts…</div>
      </div>
    </div>
  `;

  let loadedContracts = [];
  let availableTypes = [];
  let activeCategory = "all";
  let editingContract = null;

  const panel = document.getElementById("new-contract-panel");
  const typeSelect = document.getElementById("contract-type");
  const dynamicFields = document.getElementById("dynamic-rule-fields");
  const isEditingInput = document.getElementById("is-editing");
  const editorTitle = document.getElementById("editor-title");
  const nameInput = document.getElementById("contract-name");

  function openPanel() { panel.style.display = "block"; }
  function closePanel() { panel.style.display = "none"; }

  document.getElementById("btn-cancel-new-contract").addEventListener("click", closePanel);
  document.getElementById("btn-cancel-contract-bottom").addEventListener("click", closePanel);

  const onEscapeContract = (e) => {
    if (e.key === "Escape" && panel.style.display !== "none") {
      closePanel();
    }
  };
  window.addEventListener("keydown", onEscapeContract);
  onCleanup?.(() => window.removeEventListener("keydown", onEscapeContract));

  try {
    const typesRes = await API.getContractTypes();
    if (isStale()) return;
    availableTypes = typesRes.types || [];
    if (availableTypes.length > 0) {
      const builtins = availableTypes.filter((t) => t.is_builtin);
      const plugins = availableTypes.filter((t) => !t.is_builtin && t.contract_type !== "custom" && t.contract_type !== "declarative");
      let html = `<optgroup label="Built-in Contracts">`;
      builtins.forEach((t) => {
        html += `<option value="${escapeHtml(t.contract_type)}">${escapeHtml(t.contract_type)} — ${escapeHtml(t.description || t.class_name)}</option>`;
      });
      html += `</optgroup><optgroup label="Custom Rule Builder"><option value="custom" selected>custom — Declarative Rule Builder</option><option value="declarative">declarative — Declarative Rule Builder</option></optgroup>`;
      if (plugins.length > 0) {
        html += `<optgroup label="Custom Plugins">`;
        plugins.forEach((t) => {
          html += `<option value="${escapeHtml(t.contract_type)}">${escapeHtml(t.contract_type)} — ${escapeHtml(t.description || t.class_name)}</option>`;
        });
        html += `</optgroup>`;
      }
      typeSelect.innerHTML = html;
    }
  } catch (_err) {
    // Keep default fallback options
  }

  function renderDynamicFields(type, existing = {}) {
    const meta = availableTypes.find((t) => t.contract_type === type);

    if (type === "custom" || type === "declarative") {
      const cap = existing.capability || "forbidden_dependencies";
      dynamicFields.innerHTML = `
        <div style="display:flex; flex-direction:column; gap:10px;">
          <div>
            <label for="rule-custom-capability" style="display:block; font-size:11px; font-weight:600; color:var(--text-muted); margin-bottom:4px;">Rule Capability</label>
            <select id="rule-custom-capability" class="select" style="width:100%;">
              <option value="forbidden_dependencies" ${cap === "forbidden_dependencies" ? "selected" : ""}>Forbidden Dependencies</option>
              <option value="allowed_dependencies" ${cap === "allowed_dependencies" ? "selected" : ""}>Allowed Dependencies</option>
              <option value="max_dependency_limit" ${cap === "max_dependency_limit" ? "selected" : ""}>Max Dependency Limit</option>
              <option value="naming_convention" ${cap === "naming_convention" ? "selected" : ""}>Naming Convention</option>
              <option value="module_ownership" ${cap === "module_ownership" ? "selected" : ""}>Module Ownership</option>
              <option value="restricted_imports" ${cap === "restricted_imports" ? "selected" : ""}>Restricted Imports</option>
            </select>
          </div>
          <div id="custom-capability-subform"></div>
        </div>
      `;

      const renderSub = (selectedCap) => {
        const sub = document.getElementById("custom-capability-subform");
        if (!sub) return;
        if (selectedCap === "forbidden_dependencies") {
          sub.innerHTML = `
            <div style="display:flex; flex-direction:column; gap:8px;">
              <div>
                <label style="display:block; font-size:11px; font-weight:600; color:var(--text-muted); margin-bottom:2px;">Source Patterns</label>
                <input id="custom-sources" class="input mono" style="width:100%;" value="${escapeHtml((existing.source_modules || []).join(", ") || existing.source_pattern || "")}" placeholder="app.web.*">
              </div>
              <div>
                <label style="display:block; font-size:11px; font-weight:600; color:var(--text-muted); margin-bottom:2px;">Forbidden Target Patterns</label>
                <input id="custom-forbidden" class="input mono" style="width:100%;" value="${escapeHtml((existing.forbidden_modules || []).join(", ") || existing.forbidden_pattern || "")}" placeholder="app.db.*">
              </div>
              <div style="display:flex; gap:16px;">
                <label style="display:flex; align-items:center; gap:6px; font-size:12px;"><input id="custom-allow-indirect" type="checkbox" ${existing.allow_indirect ? "checked" : ""}> Allow Indirect</label>
                <label style="display:flex; align-items:center; gap:6px; font-size:12px;"><input id="custom-as-packages" type="checkbox" ${existing.as_packages !== false ? "checked" : ""}> As Packages</label>
              </div>
            </div>
          `;
        } else if (selectedCap === "allowed_dependencies") {
          sub.innerHTML = `
            <div style="display:flex; flex-direction:column; gap:8px;">
              <div>
                <label style="display:block; font-size:11px; font-weight:600; color:var(--text-muted); margin-bottom:2px;">Source Patterns</label>
                <input id="custom-sources" class="input mono" style="width:100%;" value="${escapeHtml((existing.source_modules || []).join(", ") || existing.source_pattern || "")}" placeholder="app.domain.*">
              </div>
              <div>
                <label style="display:block; font-size:11px; font-weight:600; color:var(--text-muted); margin-bottom:2px;">Allowed Targets</label>
                <input id="custom-allowed-targets" class="input mono" style="width:100%;" value="${escapeHtml((existing.allowed_targets || []).join(", "))}" placeholder="app.common.*">
              </div>
            </div>
          `;
        } else if (selectedCap === "max_dependency_limit") {
          sub.innerHTML = `
            <div style="display:grid; grid-template-columns:2fr 1fr 1fr; gap:8px;">
              <input id="custom-module-pattern" class="input mono" value="${escapeHtml((existing.module_patterns || []).join(", ") || existing.module_pattern || "*")}" placeholder="*">
              <select id="custom-metric" class="select">
                <option value="efferent" ${(existing.metric || "efferent") === "efferent" ? "selected" : ""}>Efferent</option>
                <option value="afferent" ${existing.metric === "afferent" ? "selected" : ""}>Afferent</option>
                <option value="total" ${existing.metric === "total" ? "selected" : ""}>Total</option>
              </select>
              <input id="custom-max-count" class="input mono" type="number" min="0" value="${existing.max_count ?? 5}">
            </div>
          `;
        } else if (selectedCap === "naming_convention") {
          sub.innerHTML = `
            <div style="display:grid; grid-template-columns:1fr 1fr; gap:8px;">
              <input id="custom-module-pattern" class="input mono" value="${escapeHtml(existing.module_pattern || "app.*")}" placeholder="Module pattern">
              <input id="custom-regex" class="input mono" value="${escapeHtml(existing.regex_pattern || "")}" placeholder="Regex pattern">
              <input id="custom-prefix" class="input mono" value="${escapeHtml(existing.required_prefix || "")}" placeholder="Prefix (optional)">
              <input id="custom-suffix" class="input mono" value="${escapeHtml(existing.required_suffix || "")}" placeholder="Suffix (optional)">
            </div>
            <div style="margin-top:8px;">
              <select id="custom-match-target" class="select" aria-label="Naming match target">
                <option value="leaf" ${(existing.match_target || "leaf") === "leaf" ? "selected" : ""}>Match Target: Leaf Module Name</option>
                <option value="full_path" ${existing.match_target === "full_path" ? "selected" : ""}>Match Target: Full Dotted Module Path</option>
              </select>
            </div>
          `;
        } else if (selectedCap === "module_ownership") {
          const mapStr = Object.entries(existing.ownership_map || {}).map(([k, v]) => `${k}: ${v}`).join("\n");
          sub.innerHTML = `
            <div style="display:flex; flex-direction:column; gap:8px;">
              <textarea id="custom-ownership-map" class="textarea mono" placeholder="app.billing.*: billing_team">${escapeHtml(mapStr)}</textarea>
              <label style="display:flex; align-items:center; gap:6px; font-size:12px;"><input id="custom-disallow-cross" type="checkbox" ${existing.disallow_cross_boundary !== false ? "checked" : ""}> Disallow cross-boundary imports</label>
            </div>
          `;
        } else {
          sub.innerHTML = `
            <div style="display:flex; flex-direction:column; gap:8px;">
              <input id="custom-restricted-targets" class="input mono" value="${escapeHtml((existing.restricted_targets || []).join(", "))}" placeholder="Restricted targets (e.g. subprocess, app.legacy.*)">
              <input id="custom-allowed-importers" class="input mono" value="${escapeHtml((existing.allowed_importers || []).join(", "))}" placeholder="Allowed importers (optional)">
            </div>
          `;
        }
      };

      renderSub(cap);
      document.getElementById("rule-custom-capability")?.addEventListener("change", (e) => renderSub(e.target.value));
      return;
    }

    if (type === "forbidden") {
      dynamicFields.innerHTML = `
        <div style="display:flex; flex-direction:column; gap:8px;">
          <input id="rule-sources" class="input mono" value="${escapeHtml((existing.source_modules || []).join(", "))}" placeholder="Source modules (comma-separated)">
          <input id="rule-forbidden" class="input mono" value="${escapeHtml((existing.forbidden_modules || []).join(", "))}" placeholder="Forbidden target modules">
          <div style="display:flex; gap:16px;">
            <label style="display:flex; align-items:center; gap:6px; font-size:12px;"><input id="rule-indirect" type="checkbox" ${existing.allow_indirect ? "checked" : ""}> Allow Indirect</label>
            <label style="display:flex; align-items:center; gap:6px; font-size:12px;"><input id="rule-as-packages" type="checkbox" ${existing.as_packages !== false ? "checked" : ""}> As Packages</label>
          </div>
        </div>
      `;
    } else if (type === "layers") {
      const lVal = (existing.layers || []).map((l) => (Array.isArray(l) ? l.join(", ") : l)).join("\n");
      dynamicFields.innerHTML = `
        <div style="display:flex; flex-direction:column; gap:8px;">
          <textarea id="rule-layers" class="textarea mono" placeholder="web&#10;services&#10;domain">${escapeHtml(lVal)}</textarea>
          <input id="rule-containers" class="input mono" value="${escapeHtml((existing.containers || []).join(", "))}" placeholder="Container packages (comma-separated)">
          <div style="display:flex; gap:16px;">
            <label style="display:flex; align-items:center; gap:6px; font-size:12px;"><input id="rule-closed" type="checkbox" ${existing.closed ? "checked" : ""}> Strict Closed Layers</label>
            <label style="display:flex; align-items:center; gap:6px; font-size:12px;"><input id="rule-exhaustive" type="checkbox" ${existing.exhaustive ? "checked" : ""}> Exhaustive</label>
          </div>
        </div>
      `;
    } else if (type === "independence") {
      dynamicFields.innerHTML = `<input id="rule-independent-mods" class="input mono" style="width:100%;" value="${escapeHtml((existing.modules || []).join(", "))}" placeholder="Independent modules (comma-separated)">`;
    } else if (type === "protected") {
      dynamicFields.innerHTML = `
        <div style="display:flex; flex-direction:column; gap:8px;">
          <input id="rule-protected-pkgs" class="input mono" value="${escapeHtml((existing.packages || []).join(", "))}" placeholder="Protected packages">
          <input id="rule-allowed-importers" class="input mono" value="${escapeHtml((existing.allowed_importers || []).join(", "))}" placeholder="Allowed importers">
        </div>
      `;
    } else if (type === "acyclic_siblings") {
      dynamicFields.innerHTML = `
        <div style="display:flex; flex-direction:column; gap:8px;">
          <input id="rule-parent-pkg" class="input mono" value="${escapeHtml(existing.parent_package || "")}" placeholder="Parent package root">
          <label style="display:flex; align-items:center; gap:6px; font-size:12px;"><input id="rule-recursive" type="checkbox" ${existing.recursive !== false ? "checked" : ""}> Recursive</label>
        </div>
      `;
    } else if (type === "public_interface") {
      dynamicFields.innerHTML = `
        <div style="display:flex; flex-direction:column; gap:8px;">
          <input id="rule-interface-mod" class="input mono" value="${escapeHtml(existing.module_path || "")}" placeholder="Target module path">
          <input id="rule-interface-symbols" class="input mono" value="${escapeHtml((existing.public_interface || []).join(", "))}" placeholder="Exported symbols (comma-separated)">
          <label style="display:flex; align-items:center; gap:6px; font-size:12px;"><input id="rule-interface-exclusive" type="checkbox" ${existing.exclusive !== false ? "checked" : ""}> Exclusive</label>
        </div>
      `;
    } else {
      const reqFields = meta ? meta.required_fields : [];
      const optFields = meta ? meta.optional_fields : [];
      const allFields = [...reqFields, ...optFields];
      dynamicFields.innerHTML = `
        <div style="display:flex; flex-direction:column; gap:8px;">
          ${allFields
            .map(
              (f) => `
            <div>
              <label style="display:block; font-size:11px; font-weight:600; color:var(--text-muted);">${escapeHtml(f)}</label>
              <input class="input mono custom-field-input" data-field="${escapeHtml(f)}" style="width:100%;" value="${escapeHtml(existing[f] ?? "")}">
            </div>
          `
            )
            .join("")}
          <textarea id="rule-custom-json" class="textarea mono" placeholder='{"extra": "json"}'></textarea>
        </div>
      `;
    }
  }

  renderDynamicFields(typeSelect.value);
  typeSelect.addEventListener("change", () => renderDynamicFields(typeSelect.value));

  document.getElementById("btn-toggle-new-contract").addEventListener("click", () => {
    editingContract = null;
    isEditingInput.value = "false";
    editorTitle.textContent = "Create Architectural Contract";
    nameInput.disabled = false;
    document.getElementById("create-contract-form").reset();
    typeSelect.value = "custom";
    renderDynamicFields("custom");
    openPanel();
  });

  document.getElementById("create-contract-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const name = nameInput.value.trim();
    const type = typeSelect.value;
    const severity = document.getElementById("contract-severity").value;
    const description = document.getElementById("contract-desc").value.trim();
    const basePreserved = isEditingInput.value === "true" && editingContract ? { ...editingContract } : {};
    const payload = { ...basePreserved, name, type, severity, description };

    if (type === "custom" || type === "declarative") {
      const cap = document.getElementById("rule-custom-capability").value;
      payload.capability = cap;
      if (cap === "forbidden_dependencies") {
        payload.source_modules = (document.getElementById("custom-sources")?.value || "").split(/[\n,]/).map((s) => s.trim()).filter(Boolean);
        payload.forbidden_modules = (document.getElementById("custom-forbidden")?.value || "").split(/[\n,]/).map((s) => s.trim()).filter(Boolean);
        payload.allow_indirect = document.getElementById("custom-allow-indirect")?.checked ?? false;
        payload.as_packages = document.getElementById("custom-as-packages")?.checked ?? true;
      } else if (cap === "allowed_dependencies") {
        payload.source_modules = (document.getElementById("custom-sources")?.value || "").split(/[\n,]/).map((s) => s.trim()).filter(Boolean);
        payload.allowed_targets = (document.getElementById("custom-allowed-targets")?.value || "").split(/[\n,]/).map((s) => s.trim()).filter(Boolean);
      } else if (cap === "max_dependency_limit") {
        payload.module_pattern = document.getElementById("custom-module-pattern")?.value.trim() || "*";
        payload.metric = document.getElementById("custom-metric")?.value || "efferent";
        payload.max_count = parseInt(document.getElementById("custom-max-count")?.value || "5", 10);
      } else if (cap === "naming_convention") {
        payload.module_pattern = document.getElementById("custom-module-pattern")?.value.trim() || "*";
        const p = document.getElementById("custom-prefix")?.value.trim();
        const s = document.getElementById("custom-suffix")?.value.trim();
        const r = document.getElementById("custom-regex")?.value.trim();
        if (p) payload.required_prefix = p;
        if (s) payload.required_suffix = s;
        if (r) payload.regex_pattern = r;
        payload.match_target = document.getElementById("custom-match-target")?.value || "leaf";
      } else if (cap === "module_ownership") {
        const mapObj = {};
        (document.getElementById("custom-ownership-map")?.value || "").split("\n").forEach((line) => {
          if (line.includes(":")) {
            const [k, v] = line.split(":", 2);
            mapObj[k.trim()] = v.trim();
          }
        });
        payload.ownership_map = mapObj;
        payload.disallow_cross_boundary = document.getElementById("custom-disallow-cross")?.checked ?? true;
      } else {
        payload.restricted_targets = (document.getElementById("custom-restricted-targets")?.value || "").split(/[\n,]/).map((s) => s.trim()).filter(Boolean);
        payload.allowed_importers = (document.getElementById("custom-allowed-importers")?.value || "").split(/[\n,]/).map((s) => s.trim()).filter(Boolean);
      }
    } else if (type === "forbidden") {
      payload.source_modules = (document.getElementById("rule-sources")?.value || "").split(/[\n,]/).map((s) => s.trim()).filter(Boolean);
      if (payload.source_modules.length === 0) payload.source_modules = ["*"];
      payload.forbidden_modules = (document.getElementById("rule-forbidden")?.value || "").split(/[\n,]/).map((s) => s.trim()).filter(Boolean);
      payload.allow_indirect = document.getElementById("rule-indirect")?.checked ?? false;
      payload.as_packages = document.getElementById("rule-as-packages")?.checked ?? true;
    } else if (type === "layers") {
      payload.layers = (document.getElementById("rule-layers")?.value || "").split(/[\n,]/).map((s) => s.trim()).filter(Boolean);
      if (payload.layers.length === 0) payload.layers = ["domain", "data"];
      const containers = (document.getElementById("rule-containers")?.value || "").split(",").map((s) => s.trim()).filter(Boolean);
      if (containers.length) payload.containers = containers;
      payload.closed = document.getElementById("rule-closed")?.checked || false;
      payload.exhaustive = document.getElementById("rule-exhaustive")?.checked || false;
    } else if (type === "independence") {
      payload.modules = (document.getElementById("rule-independent-mods")?.value || "").split(/[\n,]/).map((s) => s.trim()).filter(Boolean);
    } else if (type === "protected") {
      payload.packages = (document.getElementById("rule-protected-pkgs")?.value || "").split(/[\n,]/).map((s) => s.trim()).filter(Boolean);
      payload.allowed_importers = (document.getElementById("rule-allowed-importers")?.value || "").split(/[\n,]/).map((s) => s.trim()).filter(Boolean);
    } else if (type === "acyclic_siblings") {
      payload.parent_package = document.getElementById("rule-parent-pkg")?.value.trim() || "app";
      payload.recursive = document.getElementById("rule-recursive")?.checked ?? true;
    } else if (type === "public_interface") {
      payload.module_path = document.getElementById("rule-interface-mod")?.value.trim() || "";
      payload.public_interface = (document.getElementById("rule-interface-symbols")?.value || "").split(",").map((s) => s.trim()).filter(Boolean);
      payload.exclusive = document.getElementById("rule-interface-exclusive")?.checked ?? true;
    } else {
      // Collect dynamic fields generated for module_policy or third-party plugin contracts
      document.querySelectorAll(".custom-field-input").forEach((inp) => {
        const field = inp.getAttribute("data-field");
        const rawVal = inp.value.trim();
        if (!field || rawVal === "") return;
        if (rawVal.startsWith("[") || rawVal.startsWith("{")) {
          try {
            payload[field] = JSON.parse(rawVal);
            return;
          } catch (_ignore) {
            // Fall through to plain/comma parsing
          }
        }
        payload[field] = rawVal.includes(",")
          ? rawVal.split(",").map((s) => s.trim()).filter(Boolean)
          : rawVal;
      });
      const extraJsonText = document.getElementById("rule-custom-json")?.value.trim();
      if (extraJsonText) {
        try {
          const parsedExtra = JSON.parse(extraJsonText);
          if (!parsedExtra || typeof parsedExtra !== "object" || Array.isArray(parsedExtra)) {
            showToast("Invalid JSON", "Extra JSON field must be a JSON object.", "err");
            return;
          }
          Object.assign(payload, parsedExtra);
        } catch (jsonErr) {
          showToast("Invalid JSON", `Extra JSON field error: ${jsonErr.message}`, "err");
          return;
        }
      }
    }

    try {
      if (isEditingInput.value === "true") {
        await API.updateContract(name, payload);
        showToast("Contract updated", `Saved updates to ${name}.`, "pass");
      } else {
        await API.createContract(payload);
        showToast("Contract created", `Persisted ${name} to buttress.toml.`, "pass");
      }
      store.invalidateCache(["contracts", "check", "project"]);
      closePanel();
      await loadContracts();
    } catch (err) {
      showToast("Save failed", err.message, "err");
    }
  });

  document.getElementById("btn-audit-contracts").addEventListener("click", async () => {
    const auditPanel = document.getElementById("contracts-audit-panel");
    auditPanel.style.display = "block";
    auditPanel.innerHTML = `<div class="panel panel-body text-muted">Auditing contract consistency…</div>`;
    try {
      const audit = await API.auditContracts();
      const evaluationErrors = Array.isArray(audit.evaluation_errors) ? audit.evaluation_errors : [];
      const isHealthy = Boolean(audit.healthy) && evaluationErrors.length === 0;
      const evaluationErrorsHtml = evaluationErrors.length
        ? `
          <div id="contracts-audit-evaluation-errors" style="margin-top:8px;">
            <div class="text-err" style="font-weight:600; margin-bottom:4px;">Contract Evaluation Errors (${evaluationErrors.length})</div>
            ${evaluationErrors
              .map((item) => {
                const contractName = escapeHtml(item?.contract || "Unknown contract");
                const contractType = escapeHtml(item?.contract_type || "unknown");
                const errorMsg = escapeHtml(item?.error || "Unknown evaluation error");
                return `
                  <div class="audit-evaluation-error" style="margin-bottom:6px;">
                    <div class="text-err"><strong>${contractName}</strong> <span class="text-secondary">Type: ${contractType}</span></div>
                    <div class="mono text-secondary" style="white-space:pre-wrap; word-break:break-word;">${errorMsg}</div>
                  </div>
                `;
              })
              .join("")}
          </div>
        `
        : "";
      auditPanel.innerHTML = `
        <div class="panel panel-body">
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
            <span class="panel-title">Contract Consistency Audit (${audit.total_contracts} active)</span>
            <span class="status-indicator ${isHealthy ? "pass" : "warn"}"><span class="status-dot"></span>${isHealthy ? "Healthy" : "Attention Needed"}</span>
          </div>
          ${audit.conflicts?.length ? `<div class="text-err">Conflicts: ${audit.conflicts.map(escapeHtml).join(" | ")}</div>` : ""}
          ${audit.ineffective?.length ? `<div class="text-warn">Ineffective: ${audit.ineffective.map(escapeHtml).join(" | ")}</div>` : ""}
          ${(audit.stale_suppressions || []).length ? `<div class="text-warn">Stale inline suppressions (${audit.stale_suppressions.length}): ${audit.stale_suppressions.map((s) => `<span class="mono">${escapeHtml(s.rule_name || "ignore")} @ ${escapeHtml(s.file || s.source_module || "")}:${escapeHtml(String(s.line ?? ""))}</span>`).join(", ")}</div>` : ""}
          ${evaluationErrorsHtml}
          ${isHealthy ? `<div class="text-secondary">No contradicting rules, ineffective declarations, or stale suppressions found.</div>` : ""}
        </div>
      `;
    } catch (err) {
      auditPanel.innerHTML = `<div class="panel panel-body text-err">${escapeHtml(err.message)}</div>`;
    }
  });

  document.getElementById("btn-run-check").addEventListener("click", async () => {
    try {
      const res = await store.ensureCheck(true);
      showToast(
        res.passed ? "Check passed" : "Violations detected",
        res.passed ? "0 active policy violations." : `${res.active_count} active violations found.`,
        res.passed ? "pass" : "err"
      );
    } catch (err) {
      showToast("Check failed", err.message, "err");
    }
  });

  function renderTable() {
    const listEl = document.getElementById("contracts-list");
    const q = document.getElementById("contract-search-input").value.trim().toLowerCase();

    const filtered = loadedContracts.filter((c) => {
      const isCustom = c.type === "custom" || c.type === "declarative";
      const isBuiltin = BUILTIN_TYPES.has(c.type);
      const isPlugin = !isCustom && !isBuiltin;
      if (activeCategory === "builtin" && !isBuiltin) return false;
      if (activeCategory === "custom" && !isCustom) return false;
      if (activeCategory === "plugins" && !isPlugin) return false;
      if (q && !(c.name || "").toLowerCase().includes(q) && !(c.type || "").toLowerCase().includes(q)) return false;
      return true;
    });

    if (filtered.length === 0) {
      listEl.innerHTML = emptyStateHtml("No Matching Contracts", "Adjust your category tab or add a new architectural rule.");
      return;
    }

    listEl.innerHTML = `
      <div class="table-scroll">
        <table class="data-table">
          <thead>
            <tr>
              <th scope="col">Name</th>
              <th scope="col">Type</th>
              <th scope="col">Severity</th>
              <th scope="col">Definition</th>
              <th scope="col" style="text-align:right;">Actions</th>
            </tr>
          </thead>
          <tbody>
            ${filtered
              .map(
                (c) => `
              <tr>
                <td>
                  <div class="mono text-strong" style="font-weight:600;">${escapeHtml(c.name)}</div>
                  <div class="text-muted" style="font-size:11.5px;">${escapeHtml(c.description || "Enforced boundary rule")}</div>
                </td>
                <td class="mono text-secondary">${escapeHtml(c.type)}</td>
                <td>${severityDotHtml(c.severity || "error")}</td>
                <td class="mono text-secondary" style="font-size:11.5px;">${escapeHtml(summarizeContract(c))}</td>
                <td style="text-align:right; white-space:nowrap;">
                  <button class="btn btn-secondary btn-sm btn-edit-c" data-name="${escapeHtml(c.name)}" type="button">Edit</button>
                  <button class="btn btn-danger-outline btn-sm btn-del-c" data-name="${escapeHtml(c.name)}" type="button">Delete</button>
                </td>
              </tr>
            `
              )
              .join("")}
          </tbody>
        </table>
      </div>
    `;

    listEl.querySelectorAll(".btn-edit-c").forEach((btn) => {
      btn.addEventListener("click", () => {
        const c = loadedContracts.find((item) => item.name === btn.getAttribute("data-name"));
        if (!c) return;
        editingContract = c;
        isEditingInput.value = "true";
        editorTitle.textContent = `Edit Contract: ${c.name}`;
        nameInput.value = c.name;
        nameInput.disabled = true;
        typeSelect.value = c.type;
        if (typeSelect.value !== c.type && c.type) {
          const extraOpt = document.createElement("option");
          extraOpt.value = c.type;
          extraOpt.textContent = c.type;
          typeSelect.appendChild(extraOpt);
          typeSelect.value = c.type;
        }
        const sevSel = document.getElementById("contract-severity");
        const normSev = String(c.severity || "error").toLowerCase();
        sevSel.value = normSev;
        if (!sevSel.value) sevSel.value = "error";
        document.getElementById("contract-desc").value = c.description || "";
        renderDynamicFields(c.type, c);
        openPanel();
      });
    });

    listEl.querySelectorAll(".btn-del-c").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const name = btn.getAttribute("data-name");
        const ok = await openConfirmModal({
          title: "Delete Contract",
          bodyHtml: `Permanently delete architectural contract <code class="mono">${escapeHtml(name)}</code> from <code>buttress.toml</code>?`,
          confirmLabel: "Delete Contract",
          dangerous: true,
        });
        if (!ok) return;
        try {
          await API.deleteContract(name);
          store.invalidateCache(["contracts", "check", "project"]);
          showToast("Contract deleted", `Removed ${name}.`, "pass");
          await loadContracts();
        } catch (err) {
          showToast("Delete failed", err.message, "err");
        }
      });
    });
  }

  async function loadContracts() {
    const res = await store.ensureContracts(true);
    if (isStale()) return;
    loadedContracts = res.contracts || [];
    renderTable();
  }

  container.querySelectorAll("[data-contract-tab]").forEach((btn) => {
    btn.addEventListener("click", () => {
      activeCategory = btn.getAttribute("data-contract-tab");
      container.querySelectorAll("[data-contract-tab]").forEach((b) => b.classList.toggle("active", b === btn));
      renderTable();
    });
  });
  document.getElementById("contract-search-input").addEventListener("input", renderTable);

  await loadContracts();
}
