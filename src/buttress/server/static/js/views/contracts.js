/**
 * Contracts & Policies View Controller
 * Supports viewing, creating, editing, duplicating, deleting, and testing architectural contracts.
 * Enforces real configuration persistence to buttress.toml with custom declarative builder and plugin support.
 */
import { API } from "../api.js";
import { escapeHtml } from "../state.js";

export async function renderContracts(container) {
  let loadedContracts = [];
  let availableTypes = [];

  container.innerHTML = `
    <div style="display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: var(--space-3);">
      <div class="page-header">
        <h1 class="page-title">Architectural Contracts & Policies</h1>
        <p class="page-description">Enforced layer hierarchies, prohibited dependencies, declarative custom rules, and plugin contracts persisted in buttress.toml.</p>
      </div>
      <div style="display: flex; gap: var(--space-2);">
        <button id="btn-audit-contracts" class="btn btn-secondary">Audit Contracts</button>
        <button id="btn-toggle-new-contract" class="btn btn-secondary">New Contract</button>
        <button id="btn-run-check" class="btn btn-primary">Run Architecture Check</button>
      </div>
    </div>

    <div id="contracts-audit-panel" style="display: none; margin-top: var(--space-4);"></div>

    <!-- Contract Editor Panel (Modal/Drawer) -->
    <div id="new-contract-panel" class="panel" style="display: none; padding: var(--space-4); margin-top: var(--space-4); border: 1px solid var(--color-border-subtle); background: var(--color-surface);">
      <div class="panel-header" style="margin: -16px -16px 16px -16px; padding: 12px 16px; border-bottom: 1px solid var(--color-border); display: flex; align-items: center; justify-content: space-between;">
        <span id="editor-title" style="font-weight: 600; font-size: 13px;">Create Architectural Contract</span>
        <button id="btn-cancel-new-contract" class="btn btn-secondary btn-sm">Close</button>
      </div>
      <form id="create-contract-form" style="display: flex; flex-direction: column; gap: var(--space-3);">
        <input type="hidden" id="is-editing" value="false">
        
        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: var(--space-3);">
          <div>
            <label style="font-size: 11px; font-weight: 600; text-transform: uppercase; color: var(--color-text-muted); display: block; margin-bottom: 4px;">Contract Name</label>
            <input type="text" id="contract-name" class="input mono" style="width: 100%;" placeholder="e.g. ServicesNamingStandard" required>
          </div>
          <div>
            <label style="font-size: 11px; font-weight: 600; text-transform: uppercase; color: var(--color-text-muted); display: block; margin-bottom: 4px;">Contract Type</label>
            <select id="contract-type" class="select" style="width: 100%;">
              <optgroup label="Built-in Contracts">
                <option value="forbidden">forbidden - Prohibit direct or indirect dependencies</option>
                <option value="layers">layers - Strict top-to-bottom layer hierarchy</option>
                <option value="independence">independence - Mutual isolation between modules</option>
                <option value="protected">protected - Restrict internal package access</option>
                <option value="acyclic_siblings">acyclic_siblings - Prevent sibling cyclic dependencies</option>
                <option value="module_policy">module_policy - Explicit module boundaries & policies</option>
                <option value="public_interface">public_interface - Restrict cross-module calls to exported API</option>
              </optgroup>
              <optgroup label="Custom Contract Builder">
                <option value="custom" selected>custom - Declarative Architecture Rule Builder (No Python Required)</option>
              </optgroup>
            </select>
          </div>
          <div>
            <label style="font-size: 11px; font-weight: 600; text-transform: uppercase; color: var(--color-text-muted); display: block; margin-bottom: 4px;">Severity</label>
            <select id="contract-severity" class="select" style="width: 100%;">
              <option value="error">Error (Fails check / CI)</option>
              <option value="warning">Warning (Reports drift)</option>
            </select>
          </div>
        </div>

        <div>
          <label style="font-size: 11px; font-weight: 600; text-transform: uppercase; color: var(--color-text-muted); display: block; margin-bottom: 4px;">Description / Rationale</label>
          <input type="text" id="contract-desc" class="input" style="width: 100%;" placeholder="Architectural reasoning and policy guidance...">
        </div>

        <!-- Dynamic Rule Fields Container -->
        <div id="dynamic-rule-fields" style="background: var(--color-bg-subtle, #FAFAFA); padding: var(--space-3); border-radius: 6px; border: 1px solid var(--color-border-subtle, #E4E4E7);">
          <!-- Injected dynamically based on type -->
        </div>

        <div style="display: flex; justify-content: flex-end; gap: var(--space-2); margin-top: var(--space-2);">
          <button type="button" id="btn-cancel-contract-bottom" class="btn btn-secondary">Cancel</button>
          <button type="submit" id="btn-save-contract" class="btn btn-primary">Save to buttress.toml</button>
        </div>
      </form>
    </div>

    <!-- Contracts List -->
    <div id="contracts-list" class="space-y-4" style="margin-top: var(--space-4);">
      <div style="font-size: 12px; color: var(--color-text-muted);">Loading contracts...</div>
    </div>
  `;

  const panel = document.getElementById("new-contract-panel");
  const toggleBtn = document.getElementById("btn-toggle-new-contract");
  const cancelBtn = document.getElementById("btn-cancel-new-contract");
  const cancelBtnBottom = document.getElementById("btn-cancel-contract-bottom");
  const typeSelect = document.getElementById("contract-type");
  const dynamicFields = document.getElementById("dynamic-rule-fields");
  const editorTitle = document.getElementById("editor-title");
  const isEditingInput = document.getElementById("is-editing");

  // Load contract types dynamically from API and populate groups
  try {
    const typesRes = await API.getContractTypes();
    availableTypes = typesRes.types || [];
    if (availableTypes.length > 0) {
      const builtins = availableTypes.filter(t => t.is_builtin);
      const customBuilder = availableTypes.filter(t => t.contract_type === "custom" || t.contract_type === "declarative");
      const plugins = availableTypes.filter(t => !t.is_builtin && t.contract_type !== "custom" && t.contract_type !== "declarative");

      let optHtml = "";
      if (builtins.length > 0) {
        optHtml += `<optgroup label="Built-in Contracts">`;
        builtins.forEach(t => {
          optHtml += `<option value="${t.contract_type}">${t.contract_type} - ${t.description || t.class_name}</option>`;
        });
        optHtml += `</optgroup>`;
      }

      optHtml += `<optgroup label="Custom Contract Builder">`;
      optHtml += `<option value="custom" selected>custom - Declarative Architecture Rule Builder (No Python Required)</option>`;
      optHtml += `</optgroup>`;

      if (plugins.length > 0) {
        optHtml += `<optgroup label="Custom Plugins">`;
        plugins.forEach(t => {
          optHtml += `<option value="${t.contract_type}">${t.contract_type} [Custom Plugin] - ${t.description || t.class_name}</option>`;
        });
        optHtml += `</optgroup>`;
      }

      typeSelect.innerHTML = optHtml;
    }
  } catch (err) {
    console.warn("Could not load dynamic contract types:", err);
  }

  function renderDynamicFields(type, existing = {}) {
    const meta = availableTypes.find(t => t.contract_type === type);

    if (type === "custom" || type === "declarative") {
      // Generic Declarative Custom Contract Builder
      const selectedCap = existing.capability || "forbidden_dependencies";

      dynamicFields.innerHTML = `
        <div style="display: flex; flex-direction: column; gap: var(--space-3);">
          <div style="display: flex; align-items: center; justify-content: space-between; border-bottom: 1px solid var(--color-border-subtle, #E4E4E7); padding-bottom: 8px;">
            <span style="font-size: 12px; font-weight: 700; color: #7E22CE; text-transform: uppercase; letter-spacing: 0.5px;">
              Generic Custom Contract Builder
            </span>
            <span style="font-size: 11px; color: var(--color-text-muted);">Declarative • No Python Required</span>
          </div>

          <div>
            <label style="font-size: 11px; font-weight: 600; color: var(--color-text-muted); display: block; margin-bottom: 4px;">
              Rule Capability
            </label>
            <select id="rule-custom-capability" class="select" style="width: 100%;">
              <option value="forbidden_dependencies" ${selectedCap === "forbidden_dependencies" ? "selected" : ""}>Forbidden Dependencies (Prohibit dependencies between module patterns)</option>
              <option value="allowed_dependencies" ${selectedCap === "allowed_dependencies" ? "selected" : ""}>Allowed Dependencies (Allowlist outbound dependencies; flag all others)</option>
              <option value="max_dependency_limit" ${selectedCap === "max_dependency_limit" ? "selected" : ""}>Max Dependency Limit (Cap efferent or afferent coupling count)</option>
              <option value="naming_convention" ${selectedCap === "naming_convention" ? "selected" : ""}>Naming Convention (Enforce prefix, suffix, or regex on module names)</option>
              <option value="module_ownership" ${selectedCap === "module_ownership" ? "selected" : ""}>Module Ownership (Map modules to teams and restrict cross-boundary calls)</option>
              <option value="restricted_imports" ${selectedCap === "restricted_imports" ? "selected" : ""}>Restricted Imports (Prohibit sensitive packages or symbols)</option>
            </select>
          </div>

          <div id="custom-capability-subform">
            <!-- Rendered below based on capability -->
          </div>
        </div>
      `;

      function renderCapabilitySubform(cap) {
        const sub = document.getElementById("custom-capability-subform");
        if (!sub) return;

        if (cap === "forbidden_dependencies") {
          const srcVal = (existing.source_modules || []).join(", ") || existing.source_pattern || "";
          const tgtVal = (existing.forbidden_modules || []).join(", ") || existing.forbidden_pattern || "";
          const excVal = (existing.exceptions || []).join(", ");
          sub.innerHTML = `
            <div style="display: flex; flex-direction: column; gap: var(--space-2); margin-top: 4px;">
              <div>
                <label style="font-size: 11px; font-weight: 600; color: var(--color-text-muted); display: block; margin-bottom: 2px;">Source Module Pattern(s)</label>
                <input type="text" id="custom-sources" class="input mono" style="width: 100%;" value="${srcVal}" placeholder="e.g. app.presentation.*, app.api.*" required>
              </div>
              <div>
                <label style="font-size: 11px; font-weight: 600; color: var(--color-text-muted); display: block; margin-bottom: 2px;">Forbidden Target Pattern(s)</label>
                <input type="text" id="custom-forbidden" class="input mono" style="width: 100%;" value="${tgtVal}" placeholder="e.g. app.data.*, app.db.*" required>
              </div>
              <div>
                <label style="font-size: 11px; font-weight: 600; color: var(--color-text-muted); display: block; margin-bottom: 2px;">Exceptions (optional, comma-separated e.g. app.presentation.health -> app.db)</label>
                <input type="text" id="custom-exceptions" class="input mono" style="width: 100%;" value="${excVal}" placeholder="e.g. app.presentation.health -> app.db">
              </div>
              <div style="display: flex; gap: var(--space-4); margin-top: 4px;">
                <label style="display: flex; align-items: center; gap: 6px; font-size: 12px; cursor: pointer;">
                  <input type="checkbox" id="custom-allow-indirect" ${existing.allow_indirect ? "checked" : ""}> Allow Indirect Dependencies
                </label>
                <label style="display: flex; align-items: center; gap: 6px; font-size: 12px; cursor: pointer;">
                  <input type="checkbox" id="custom-as-packages" ${existing.as_packages !== false ? "checked" : ""}> Treat as Packages (include subpackages)
                </label>
              </div>
            </div>
          `;
        } else if (cap === "allowed_dependencies") {
          const srcVal = (existing.source_modules || []).join(", ") || existing.source_pattern || "";
          const allowedVal = (existing.allowed_targets || []).join(", ");
          sub.innerHTML = `
            <div style="display: flex; flex-direction: column; gap: var(--space-2); margin-top: 4px;">
              <div>
                <label style="font-size: 11px; font-weight: 600; color: var(--color-text-muted); display: block; margin-bottom: 2px;">Source Module Pattern(s)</label>
                <input type="text" id="custom-sources" class="input mono" style="width: 100%;" value="${srcVal}" placeholder="e.g. app.domain.*" required>
              </div>
              <div>
                <label style="font-size: 11px; font-weight: 600; color: var(--color-text-muted); display: block; margin-bottom: 2px;">Allowed Outbound Targets (comma or line separated)</label>
                <input type="text" id="custom-allowed-targets" class="input mono" style="width: 100%;" value="${allowedVal}" placeholder="e.g. app.domain.*, app.common.*, typing.*" required>
              </div>
              <div style="margin-top: 4px;">
                <label style="display: flex; align-items: center; gap: 6px; font-size: 12px; cursor: pointer;">
                  <input type="checkbox" id="custom-as-packages" ${existing.as_packages !== false ? "checked" : ""}> Treat as Packages
                </label>
              </div>
            </div>
          `;
        } else if (cap === "max_dependency_limit") {
          const modVal = (existing.module_patterns || []).join(", ") || existing.module_pattern || "*";
          const metricVal = existing.metric || "efferent";
          const maxVal = existing.max_count !== undefined ? existing.max_count : 5;
          sub.innerHTML = `
            <div style="display: flex; flex-direction: column; gap: var(--space-2); margin-top: 4px;">
              <div>
                <label style="font-size: 11px; font-weight: 600; color: var(--color-text-muted); display: block; margin-bottom: 2px;">Target Module Pattern(s)</label>
                <input type="text" id="custom-module-pattern" class="input mono" style="width: 100%;" value="${modVal}" placeholder="e.g. app.services.* or *" required>
              </div>
              <div style="display: grid; grid-template-columns: 1fr 1fr; gap: var(--space-2);">
                <div>
                  <label style="font-size: 11px; font-weight: 600; color: var(--color-text-muted); display: block; margin-bottom: 2px;">Coupling Metric</label>
                  <select id="custom-metric" class="select" style="width: 100%;">
                    <option value="efferent" ${metricVal === "efferent" ? "selected" : ""}>Efferent (Fan-out / Outgoing Dependencies)</option>
                    <option value="afferent" ${metricVal === "afferent" ? "selected" : ""}>Afferent (Fan-in / Incoming Dependents)</option>
                    <option value="total" ${metricVal === "total" ? "selected" : ""}>Total (Efferent + Afferent)</option>
                  </select>
                </div>
                <div>
                  <label style="font-size: 11px; font-weight: 600; color: var(--color-text-muted); display: block; margin-bottom: 2px;">Maximum Allowed Count</label>
                  <input type="number" id="custom-max-count" class="input mono" style="width: 100%;" value="${maxVal}" min="0" required>
                </div>
              </div>
            </div>
          `;
        } else if (cap === "naming_convention") {
          const modVal = (existing.module_patterns || []).join(", ") || existing.module_pattern || "app.services.*";
          const pfxVal = existing.required_prefix || "";
          const sfxVal = existing.required_suffix || "";
          const regVal = existing.regex_pattern || "";
          sub.innerHTML = `
            <div style="display: flex; flex-direction: column; gap: var(--space-2); margin-top: 4px;">
              <div>
                <label style="font-size: 11px; font-weight: 600; color: var(--color-text-muted); display: block; margin-bottom: 2px;">Target Module Pattern(s)</label>
                <input type="text" id="custom-module-pattern" class="input mono" style="width: 100%;" value="${modVal}" placeholder="e.g. app.services.*" required>
              </div>
              <div style="display: grid; grid-template-columns: 1fr 1fr; gap: var(--space-2);">
                <div>
                  <label style="font-size: 11px; font-weight: 600; color: var(--color-text-muted); display: block; margin-bottom: 2px;">Required Prefix (optional)</label>
                  <input type="text" id="custom-prefix" class="input mono" style="width: 100%;" value="${pfxVal}" placeholder="e.g. service_">
                </div>
                <div>
                  <label style="font-size: 11px; font-weight: 600; color: var(--color-text-muted); display: block; margin-bottom: 2px;">Required Suffix (optional)</label>
                  <input type="text" id="custom-suffix" class="input mono" style="width: 100%;" value="${sfxVal}" placeholder="e.g. _service">
                </div>
              </div>
              <div>
                <label style="font-size: 11px; font-weight: 600; color: var(--color-text-muted); display: block; margin-bottom: 2px;">Regex Pattern (optional)</label>
                <input type="text" id="custom-regex" class="input mono" style="width: 100%;" value="${regVal}" placeholder="e.g. ^[a-z0-9_]+_service$">
              </div>
            </div>
          `;
        } else if (cap === "module_ownership") {
          const mapStr = Object.entries(existing.ownership_map || {}).map(([k, v]) => `${k}: ${v}`).join("\n");
          const crossStr = (existing.allowed_cross_boundary || []).map(p => typeof p === 'string' ? p : `${p.from} -> ${p.to}`).join(", ");
          sub.innerHTML = `
            <div style="display: flex; flex-direction: column; gap: var(--space-2); margin-top: 4px;">
              <div>
                <label style="font-size: 11px; font-weight: 600; color: var(--color-text-muted); display: block; margin-bottom: 2px;">Ownership Mappings (Pattern: Team, one per line)</label>
                <textarea id="custom-ownership-map" class="input mono" style="width: 100%; height: 70px; resize: vertical;" placeholder="app.billing.*: billing_team&#10;app.auth.*: auth_team">${mapStr}</textarea>
              </div>
              <div>
                <label style="font-size: 11px; font-weight: 600; color: var(--color-text-muted); display: block; margin-bottom: 2px;">Allowed Cross-Boundary Dependencies (optional, comma-separated e.g. billing_team -> auth_team)</label>
                <input type="text" id="custom-allowed-cross" class="input mono" style="width: 100%;" value="${crossStr}" placeholder="e.g. billing_team -> auth_team">
              </div>
              <div style="margin-top: 4px;">
                <label style="display: flex; align-items: center; gap: 6px; font-size: 12px; cursor: pointer;">
                  <input type="checkbox" id="custom-disallow-cross" ${existing.disallow_cross_boundary !== false ? "checked" : ""}> Disallow Cross-Boundary Calls Unless Explicitly Allowed
                </label>
              </div>
            </div>
          `;
        } else if (cap === "restricted_imports") {
          const tgtVal = (existing.restricted_targets || []).join(", ");
          const impVal = (existing.allowed_importers || []).join(", ");
          sub.innerHTML = `
            <div style="display: flex; flex-direction: column; gap: var(--space-2); margin-top: 4px;">
              <div>
                <label style="font-size: 11px; font-weight: 600; color: var(--color-text-muted); display: block; margin-bottom: 2px;">Restricted Import Targets (comma or line separated)</label>
                <input type="text" id="custom-restricted-targets" class="input mono" style="width: 100%;" value="${tgtVal}" placeholder="e.g. os.system, subprocess, app.legacy.*" required>
              </div>
              <div>
                <label style="font-size: 11px; font-weight: 600; color: var(--color-text-muted); display: block; margin-bottom: 2px;">Allowed Importers (comma or line separated)</label>
                <input type="text" id="custom-allowed-importers" class="input mono" style="width: 100%;" value="${impVal}" placeholder="e.g. app.compat.*, app.sys_utils">
              </div>
              <div style="margin-top: 4px;">
                <label style="display: flex; align-items: center; gap: 6px; font-size: 12px; cursor: pointer;">
                  <input type="checkbox" id="custom-as-packages" ${existing.as_packages !== false ? "checked" : ""}> Treat as Packages
                </label>
              </div>
            </div>
          `;
        }
      }

      renderCapabilitySubform(selectedCap);

      const capSelect = document.getElementById("rule-custom-capability");
      if (capSelect) {
        capSelect.addEventListener("change", () => {
          renderCapabilitySubform(capSelect.value);
        });
      }

      return;
    }

    if (type === "forbidden") {
      const srcVal = (existing.source_modules || []).join(", ");
      const tgtVal = (existing.forbidden_modules || []).join(", ");
      dynamicFields.innerHTML = `
        <div style="display: flex; flex-direction: column; gap: var(--space-2);">
          <div>
            <label style="font-size: 11px; font-weight: 600; color: var(--color-text-muted); display: block; margin-bottom: 2px;">Source Modules (comma or line separated)</label>
            <input type="text" id="rule-sources" class="input mono" style="width: 100%;" value="${srcVal}" placeholder="e.g. app.presentation, app.api">
          </div>
          <div>
            <label style="font-size: 11px; font-weight: 600; color: var(--color-text-muted); display: block; margin-bottom: 2px;">Forbidden Target Modules (comma or line separated)</label>
            <input type="text" id="rule-forbidden" class="input mono" style="width: 100%;" value="${tgtVal}" placeholder="e.g. app.data, app.db">
          </div>
          <div style="display: flex; gap: var(--space-4); margin-top: 4px;">
            <label style="display: flex; align-items: center; gap: 6px; font-size: 12px; cursor: pointer;">
              <input type="checkbox" id="rule-indirect" ${existing.allow_indirect ? "checked" : ""}> Allow Indirect Dependencies
            </label>
            <label style="display: flex; align-items: center; gap: 6px; font-size: 12px; cursor: pointer;">
              <input type="checkbox" id="rule-as-packages" ${existing.as_packages !== false ? "checked" : ""}> Treat as Packages (include subpackages)
            </label>
          </div>
        </div>
      `;
    } else if (type === "layers") {
      const layersVal = (existing.layers || []).map(l => Array.isArray(l) ? l.join(", ") : l).join("\n");
      const containersVal = (existing.containers || []).join(", ");
      dynamicFields.innerHTML = `
        <div style="display: flex; flex-direction: column; gap: var(--space-2);">
          <div>
            <label style="font-size: 11px; font-weight: 600; color: var(--color-text-muted); display: block; margin-bottom: 2px;">Ordered Layers (Top to Bottom, one per line or comma-separated)</label>
            <textarea id="rule-layers" class="input mono" style="width: 100%; height: 70px; resize: vertical;" placeholder="presentation&#10;domain&#10;data">${layersVal}</textarea>
          </div>
          <div>
            <label style="font-size: 11px; font-weight: 600; color: var(--color-text-muted); display: block; margin-bottom: 2px;">Package Containers (optional, comma-separated)</label>
            <input type="text" id="rule-containers" class="input mono" style="width: 100%;" value="${containersVal}" placeholder="e.g. app">
          </div>
          <div style="display: flex; gap: var(--space-4); margin-top: 4px;">
            <label style="display: flex; align-items: center; gap: 6px; font-size: 12px; cursor: pointer;">
              <input type="checkbox" id="rule-closed" ${existing.closed ? "checked" : ""}> Strict Closed Layers (adjacent downward only)
            </label>
            <label style="display: flex; align-items: center; gap: 6px; font-size: 12px; cursor: pointer;">
              <input type="checkbox" id="rule-exhaustive" ${existing.exhaustive ? "checked" : ""}> Exhaustive (all submodules must belong to a layer)
            </label>
          </div>
        </div>
      `;
    } else if (type === "independence") {
      const modsVal = (existing.modules || []).join(", ");
      dynamicFields.innerHTML = `
        <div style="display: flex; flex-direction: column; gap: var(--space-2);">
          <div>
            <label style="font-size: 11px; font-weight: 600; color: var(--color-text-muted); display: block; margin-bottom: 2px;">Mutually Independent Modules (comma-separated)</label>
            <input type="text" id="rule-independent-mods" class="input mono" style="width: 100%;" value="${modsVal}" placeholder="e.g. app.billing, app.auth, app.reporting">
          </div>
        </div>
      `;
    } else if (type === "protected") {
      const pkgsVal = (existing.packages || []).join(", ");
      const impVal = (existing.allowed_importers || []).join(", ");
      dynamicFields.innerHTML = `
        <div style="display: flex; flex-direction: column; gap: var(--space-2);">
          <div>
            <label style="font-size: 11px; font-weight: 600; color: var(--color-text-muted); display: block; margin-bottom: 2px;">Protected Package Roots (comma-separated)</label>
            <input type="text" id="rule-protected-pkgs" class="input mono" style="width: 100%;" value="${pkgsVal}" placeholder="e.g. app.core, app.internal">
          </div>
          <div>
            <label style="font-size: 11px; font-weight: 600; color: var(--color-text-muted); display: block; margin-bottom: 2px;">Allowed Importers (comma-separated)</label>
            <input type="text" id="rule-allowed-importers" class="input mono" style="width: 100%;" value="${impVal}" placeholder="e.g. app.services, app.main">
          </div>
        </div>
      `;
    } else if (type === "acyclic_siblings") {
      const parentVal = existing.parent_package || "";
      dynamicFields.innerHTML = `
        <div style="display: flex; flex-direction: column; gap: var(--space-2);">
          <div>
            <label style="font-size: 11px; font-weight: 600; color: var(--color-text-muted); display: block; margin-bottom: 2px;">Parent Package Root</label>
            <input type="text" id="rule-parent-pkg" class="input mono" style="width: 100%;" value="${parentVal}" placeholder="e.g. app.domain">
          </div>
          <div style="margin-top: 4px;">
            <label style="display: flex; align-items: center; gap: 6px; font-size: 12px; cursor: pointer;">
              <input type="checkbox" id="rule-recursive" ${existing.recursive !== false ? "checked" : ""}> Recursive (detect cycles across nested child packages)
            </label>
          </div>
        </div>
      `;
    } else if (type === "public_interface") {
      const modVal = existing.module_path || "";
      const ifaceVal = (existing.public_interface || []).join(", ");
      dynamicFields.innerHTML = `
        <div style="display: flex; flex-direction: column; gap: var(--space-2);">
          <div>
            <label style="font-size: 11px; font-weight: 600; color: var(--color-text-muted); display: block; margin-bottom: 2px;">Target Module Path</label>
            <input type="text" id="rule-interface-mod" class="input mono" style="width: 100%;" value="${modVal}" placeholder="e.g. app.domain" required>
          </div>
          <div>
            <label style="font-size: 11px; font-weight: 600; color: var(--color-text-muted); display: block; margin-bottom: 2px;">Exposed Interface Symbols (comma-separated)</label>
            <input type="text" id="rule-interface-symbols" class="input mono" style="width: 100%;" value="${ifaceVal}" placeholder="e.g. UserService, OrderService" required>
          </div>
          <div style="margin-top: 4px;">
            <label style="display: flex; align-items: center; gap: 6px; font-size: 12px; cursor: pointer;">
              <input type="checkbox" id="rule-interface-exclusive" ${existing.exclusive !== false ? "checked" : ""}> Exclusive (prohibit all unlisted symbol imports)
            </label>
          </div>
        </div>
      `;
    } else {
      // Custom Plugin Contract Dynamic Configuration
      const reqFields = meta ? meta.required_fields : [];
      const optFields = meta ? meta.optional_fields : [];
      const allFields = [...reqFields, ...optFields];

      let inputsHtml = "";
      if (allFields.length > 0) {
        inputsHtml = allFields.map(f => {
          const val = existing[f] !== undefined ? existing[f] : "";
          const isReq = reqFields.includes(f);
          return `
            <div>
              <label style="font-size: 11px; font-weight: 600; color: var(--color-text-muted); display: block; margin-bottom: 2px;">
                ${f} ${isReq ? '<span style="color: var(--color-err);">*</span>' : '(optional)'}
              </label>
              <input type="text" class="input mono custom-field-input" data-field="${f}" style="width: 100%;" value="${val}" ${isReq ? "required" : ""}>
            </div>
          `;
        }).join("");
      }

      // Fallback JSON / Extra parameters
      const extraParams = { ...existing };
      delete extraParams.name;
      delete extraParams.type;
      delete extraParams.severity;
      delete extraParams.description;
      allFields.forEach(f => delete extraParams[f]);
      const extraJson = Object.keys(extraParams).length > 0 ? JSON.stringify(extraParams, null, 2) : "";

      dynamicFields.innerHTML = `
        <div style="display: flex; flex-direction: column; gap: var(--space-2);">
          <div style="font-size: 12px; font-weight: 600; color: #7E22CE; margin-bottom: 4px;">
            Custom Plugin: ${meta ? meta.class_name : type}
          </div>
          ${inputsHtml}
          <div>
            <label style="font-size: 11px; font-weight: 600; color: var(--color-text-muted); display: block; margin-bottom: 2px;">Additional Parameters (JSON format, optional)</label>
            <textarea id="rule-custom-json" class="input mono" style="width: 100%; height: 60px; resize: vertical;" placeholder='{"key": "value"}'>${extraJson}</textarea>
          </div>
        </div>
      `;
    }
  }

  // Initial field rendering
  renderDynamicFields(typeSelect.value);

  typeSelect.addEventListener("change", () => {
    renderDynamicFields(typeSelect.value);
  });

  toggleBtn.addEventListener("click", () => {
    isEditingInput.value = "false";
    editorTitle.textContent = "Create Architectural Contract";
    document.getElementById("contract-name").disabled = false;
    document.getElementById("create-contract-form").reset();
    typeSelect.value = "custom";
    renderDynamicFields("custom");
    panel.style.display = "block";
  });

  function closePanel() {
    panel.style.display = "none";
  }

  cancelBtn.addEventListener("click", closePanel);
  cancelBtnBottom.addEventListener("click", closePanel);

  window.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && panel.style.display !== "none") {
      closePanel();
    }
  });

  document.getElementById("create-contract-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const name = document.getElementById("contract-name").value.trim();
    const type = document.getElementById("contract-type").value;
    const severity = document.getElementById("contract-severity").value;
    const description = document.getElementById("contract-desc").value.trim();

    const payload = { name, type, severity, description };

    if (type === "custom" || type === "declarative") {
      const cap = document.getElementById("rule-custom-capability").value;
      payload.capability = cap;

      if (cap === "forbidden_dependencies") {
        const srcEl = document.getElementById("custom-sources");
        const tgtEl = document.getElementById("custom-forbidden");
        const excEl = document.getElementById("custom-exceptions");
        payload.source_modules = (srcEl ? srcEl.value : "").split(/[\n,]/).map(s => s.trim()).filter(Boolean);
        payload.forbidden_modules = (tgtEl ? tgtEl.value : "").split(/[\n,]/).map(s => s.trim()).filter(Boolean);
        payload.allow_indirect = document.getElementById("custom-allow-indirect")?.checked ?? false;
        payload.as_packages = document.getElementById("custom-as-packages")?.checked ?? true;
        if (excEl && excEl.value.trim()) {
          payload.exceptions = excEl.value.split(/[\n,]/).map(s => s.trim()).filter(Boolean);
        }
      } else if (cap === "allowed_dependencies") {
        const srcEl = document.getElementById("custom-sources");
        const tgtEl = document.getElementById("custom-allowed-targets");
        payload.source_modules = (srcEl ? srcEl.value : "").split(/[\n,]/).map(s => s.trim()).filter(Boolean);
        payload.allowed_targets = (tgtEl ? tgtEl.value : "").split(/[\n,]/).map(s => s.trim()).filter(Boolean);
        payload.as_packages = document.getElementById("custom-as-packages")?.checked ?? true;
      } else if (cap === "max_dependency_limit") {
        const modEl = document.getElementById("custom-module-pattern");
        const metricEl = document.getElementById("custom-metric");
        const maxEl = document.getElementById("custom-max-count");
        payload.module_pattern = (modEl ? modEl.value : "").trim() || "*";
        payload.metric = metricEl ? metricEl.value : "efferent";
        payload.max_count = maxEl ? parseInt(maxEl.value, 10) : 5;
      } else if (cap === "naming_convention") {
        const modEl = document.getElementById("custom-module-pattern");
        const pfxEl = document.getElementById("custom-prefix");
        const sfxEl = document.getElementById("custom-suffix");
        const regEl = document.getElementById("custom-regex");
        payload.module_pattern = (modEl ? modEl.value : "").trim() || "*";
        if (pfxEl && pfxEl.value.trim()) payload.required_prefix = pfxEl.value.trim();
        if (sfxEl && sfxEl.value.trim()) payload.required_suffix = sfxEl.value.trim();
        if (regEl && regEl.value.trim()) payload.regex_pattern = regEl.value.trim();
      } else if (cap === "module_ownership") {
        const mapEl = document.getElementById("custom-ownership-map");
        const crossEl = document.getElementById("custom-allowed-cross");
        const mapLines = (mapEl ? mapEl.value : "").split("\n").map(s => s.trim()).filter(Boolean);
        const mapObj = {};
        for (const line of mapLines) {
          if (line.includes(":")) {
            const [p, o] = line.split(":", 2);
            mapObj[p.trim()] = o.trim();
          }
        }
        payload.ownership_map = mapObj;
        payload.disallow_cross_boundary = document.getElementById("custom-disallow-cross")?.checked ?? true;
        if (crossEl && crossEl.value.trim()) {
          payload.allowed_cross_boundary = crossEl.value.split(/[\n,]/).map(s => s.trim()).filter(Boolean);
        }
      } else if (cap === "restricted_imports") {
        const tgtEl = document.getElementById("custom-restricted-targets");
        const impEl = document.getElementById("custom-allowed-importers");
        payload.restricted_targets = (tgtEl ? tgtEl.value : "").split(/[\n,]/).map(s => s.trim()).filter(Boolean);
        if (impEl && impEl.value.trim()) {
          payload.allowed_importers = impEl.value.split(/[\n,]/).map(s => s.trim()).filter(Boolean);
        }
        payload.as_packages = document.getElementById("custom-as-packages")?.checked ?? true;
      }
    } else if (type === "forbidden") {
      const srcEl = document.getElementById("rule-sources");
      const tgtEl = document.getElementById("rule-forbidden");
      const srcList = (srcEl ? srcEl.value : "").split(/[\n,]/).map(s => s.trim()).filter(Boolean);
      payload.source_modules = srcList.length > 0 ? srcList : ["*"];
      payload.forbidden_modules = (tgtEl ? tgtEl.value : "").split(/[\n,]/).map(s => s.trim()).filter(Boolean);
      const indEl = document.getElementById("rule-indirect");
      payload.allow_indirect = indEl ? indEl.checked : false;
      const pkgEl = document.getElementById("rule-as-packages");
      payload.as_packages = pkgEl ? pkgEl.checked : true;
    } else if (type === "layers") {
      const layersEl = document.getElementById("rule-layers");
      const layerList = (layersEl ? layersEl.value : "").split(/[\n,]/).map(s => s.trim()).filter(Boolean);
      payload.layers = layerList.length > 0 ? layerList : ["domain", "data"];
      const containersStr = (document.getElementById("rule-containers")?.value || "").trim();
      if (containersStr) {
        payload.containers = containersStr.split(",").map(s => s.trim()).filter(Boolean);
      }
      payload.closed = document.getElementById("rule-closed")?.checked || false;
      payload.exhaustive = document.getElementById("rule-exhaustive")?.checked || false;
    } else if (type === "independence") {
      const indModsEl = document.getElementById("rule-independent-mods");
      const modL = (indModsEl ? indModsEl.value : "").split(/[\n,]/).map(s => s.trim()).filter(Boolean);
      payload.modules = modL.length > 0 ? modL : ["app.a", "app.b"];
    } else if (type === "protected") {
      const pkgsEl = document.getElementById("rule-protected-pkgs");
      const impEl = document.getElementById("rule-allowed-importers");
      const pL = (pkgsEl ? pkgsEl.value : "").split(/[\n,]/).map(s => s.trim()).filter(Boolean);
      const iL = (impEl ? impEl.value : "").split(/[\n,]/).map(s => s.trim()).filter(Boolean);
      payload.packages = pL.length > 0 ? pL : ["app.internal"];
      payload.allowed_importers = iL.length > 0 ? iL : ["app.services"];
    } else if (type === "acyclic_siblings") {
      const pPkgEl = document.getElementById("rule-parent-pkg");
      payload.parent_package = (pPkgEl?.value || "").trim() || "app";
      payload.recursive = document.getElementById("rule-recursive")?.checked ?? true;
    } else if (type === "public_interface") {
      payload.module_path = (document.getElementById("rule-interface-mod")?.value || "").trim();
      const ifaceStr = document.getElementById("rule-interface-symbols")?.value || "";
      payload.public_interface = ifaceStr.split(",").map(s => s.trim()).filter(Boolean);
      payload.exclusive = document.getElementById("rule-interface-exclusive")?.checked ?? true;
    } else {
      // Custom Plugin Contract Dynamic Configuration
      const customInputs = dynamicFields.querySelectorAll(".custom-field-input");
      customInputs.forEach(input => {
        const fieldName = input.getAttribute("data-field");
        let val = input.value.trim();
        if (val === "true") val = true;
        else if (val === "false") val = false;
        else if (!isNaN(val) && val !== "") val = Number(val);
        payload[fieldName] = val;
      });

      const extraJsonEl = document.getElementById("rule-custom-json");
      if (extraJsonEl && extraJsonEl.value.trim()) {
        try {
          const parsed = JSON.parse(extraJsonEl.value.trim());
          Object.assign(payload, parsed);
        } catch (err) {
          alert(`Invalid JSON in Additional Parameters: ${err.message}`);
          return;
        }
      }
    }

    try {
      if (isEditingInput.value === "true") {
        await API.updateContract(name, payload);
      } else {
        await API.createContract(payload);
      }
      panel.style.display = "none";
      document.getElementById("create-contract-form").reset();
      await loadContracts();
    } catch (err) {
      alert(`Failed to save contract: ${err.message}`);
    }
  });

  document.getElementById("btn-audit-contracts").addEventListener("click", async () => {
    const auditPanel = document.getElementById("contracts-audit-panel");
    auditPanel.style.display = "block";
    auditPanel.innerHTML = `<div class="panel" style="padding: var(--space-3); font-size: 12px; color: var(--color-text-muted);">Auditing contracts...</div>`;
    try {
      const audit = await API.auditContracts();
      const staleCount = (audit.stale_suppressions || []).length;
      auditPanel.innerHTML = `
        <div class="panel" style="padding: var(--space-4);">
          <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: var(--space-2);">
            <span style="font-weight: 600; font-size: 13px;">Contract Audit (${audit.total_contracts} active)</span>
            <span class="status-indicator ${audit.healthy ? "pass" : "warn"}"><span class="status-dot"></span> ${audit.healthy ? "Healthy" : "Warnings Found"}</span>
          </div>
          ${audit.conflicts.length > 0 ? `<div style="font-size: 12px; color: var(--color-err); margin-top: 6px;">Conflicts: ${audit.conflicts.map(c => escapeHtml(c)).join(" | ")}</div>` : ""}
          ${audit.ineffective.length > 0 ? `<div style="font-size: 12px; color: #D97706; margin-top: 6px;">Ineffective rules: ${audit.ineffective.map(w => escapeHtml(w)).join(" | ")}</div>` : ""}
          ${staleCount > 0 ? `<div style="font-size: 12px; color: #D97706; margin-top: 6px;">Stale inline ignores: ${staleCount}</div>` : ""}
          ${audit.healthy ? `<div style="font-size: 12px; color: var(--color-text-secondary);">No conflicting, ineffective, or stale rules detected.</div>` : ""}
        </div>
      `;
    } catch (e) {
      auditPanel.innerHTML = `<div class="panel" style="padding: var(--space-3); color: var(--color-err); font-size: 12px;">Audit failed: ${escapeHtml(e.message)}</div>`;
    }
  });

  document.getElementById("btn-run-check").addEventListener("click", async () => {
    const btn = document.getElementById("btn-run-check");
    btn.textContent = "Checking...";
    try {
      const res = await API.runCheck();
      alert(`Architecture Check Result: ${res.passed ? "PASSED (0 violations)" : "FAILED (" + res.active_count + " violations)"}`);
    } catch (e) {
      alert(`Check failed: ${e.message}`);
    } finally {
      btn.textContent = "Run Architecture Check";
    }
  });

  window.editContractItem = (contractName) => {
    const c = loadedContracts.find(item => item.name === contractName);
    if (!c) return;

    isEditingInput.value = "true";
    editorTitle.textContent = `Edit Contract: ${c.name}`;
    document.getElementById("contract-name").value = c.name;
    document.getElementById("contract-name").disabled = true;
    document.getElementById("contract-type").value = c.type;
    document.getElementById("contract-severity").value = c.severity || "error";
    document.getElementById("contract-desc").value = c.description || "";

    renderDynamicFields(c.type, c);
    panel.style.display = "block";
    panel.scrollIntoView({ behavior: "smooth" });
  };

  window.duplicateContractItem = (contractName) => {
    const c = loadedContracts.find(item => item.name === contractName);
    if (!c) return;

    isEditingInput.value = "false";
    editorTitle.textContent = `Duplicate Contract: ${c.name}`;
    document.getElementById("contract-name").value = `${c.name}Copy`;
    document.getElementById("contract-name").disabled = false;
    document.getElementById("contract-type").value = c.type;
    document.getElementById("contract-severity").value = c.severity || "error";
    document.getElementById("contract-desc").value = c.description || "";

    renderDynamicFields(c.type, c);
    panel.style.display = "block";
    panel.scrollIntoView({ behavior: "smooth" });
  };

  window.deleteContractItem = async (contractName) => {
    if (!confirm(`Are you sure you want to permanently delete contract '${contractName}' from buttress.toml?`)) {
      return;
    }
    try {
      await API.deleteContract(contractName);
      await loadContracts();
    } catch (err) {
      alert(`Failed to delete contract: ${err.message}`);
    }
  };

  async function loadContracts() {
    const listContainer = document.getElementById("contracts-list");
    try {
      const res = await API.getContracts();
      loadedContracts = res.contracts || [];

      if (loadedContracts.length === 0) {
        listContainer.innerHTML = `
          <div class="panel empty-state" style="padding: var(--space-6); text-align: center;">
            <div class="empty-state-title" style="font-weight: 600; font-size: 14px; margin-bottom: 6px;">No Architectural Contracts Configured</div>
            <p class="empty-state-desc" style="font-size: 12px; color: var(--color-text-muted); max-width: 500px; margin: 0 auto;">No boundary rules are currently defined in buttress.toml. Click 'New Contract' above to enforce layer hierarchies, forbidden dependencies, declarative custom rules, or plugin contracts.</p>
          </div>
        `;
        return;
      }

      listContainer.innerHTML = loadedContracts.map(c => {
        const typeMeta = availableTypes.find(t => t.contract_type === c.type);
        const isCustomBuilder = c.type === "custom" || c.type === "declarative";
        const isBuiltin = typeMeta ? typeMeta.is_builtin : ["forbidden", "layers", "independence", "protected", "acyclic_siblings", "module_policy", "public_interface"].includes(c.type);

        let detailsHtml = "";
        if (isCustomBuilder) {
          const cap = c.capability || "forbidden_dependencies";
          if (cap === "forbidden_dependencies") {
            const src = (c.source_modules || []).join(", ") || c.source_pattern || "*";
            const tgt = (c.forbidden_modules || []).join(", ") || c.forbidden_pattern || "*";
            detailsHtml = `<div class="mono text-[11px] text-[#71717A]"><span style="color: #7E22CE; font-weight: 600;">[Forbidden Dependencies]</span> <span style="color: var(--color-warning, #D97706);">${src}</span> &rarr; <span style="color: var(--color-err, #DC2626);">${tgt}</span> (indirect=${c.allow_indirect ?? false})</div>`;
          } else if (cap === "allowed_dependencies") {
            const src = (c.source_modules || []).join(", ") || c.source_pattern || "*";
            const allowed = (c.allowed_targets || []).join(", ");
            detailsHtml = `<div class="mono text-[11px] text-[#71717A]"><span style="color: #7E22CE; font-weight: 600;">[Allowed Dependencies]</span> ${src} only allowed to depend on: <span style="color: #16A34A;">${allowed}</span></div>`;
          } else if (cap === "max_dependency_limit") {
            detailsHtml = `<div class="mono text-[11px] text-[#71717A]"><span style="color: #7E22CE; font-weight: 600;">[Max Dependencies]</span> Pattern: ${c.module_pattern || "*"} | Metric: ${c.metric || "efferent"} | Max: <b>${c.max_count ?? 5}</b></div>`;
          } else if (cap === "naming_convention") {
            const rules = [];
            if (c.required_prefix) rules.push(`prefix="${c.required_prefix}"`);
            if (c.required_suffix) rules.push(`suffix="${c.required_suffix}"`);
            if (c.regex_pattern) rules.push(`regex="${c.regex_pattern}"`);
            detailsHtml = `<div class="mono text-[11px] text-[#71717A]"><span style="color: #7E22CE; font-weight: 600;">[Naming Convention]</span> Pattern: ${c.module_pattern || "*"} | Standards: ${rules.join(", ") || "none"}</div>`;
          } else if (cap === "module_ownership") {
            const count = Object.keys(c.ownership_map || {}).length;
            detailsHtml = `<div class="mono text-[11px] text-[#71717A]"><span style="color: #7E22CE; font-weight: 600;">[Module Ownership]</span> ${count} team boundary rules | Cross-boundary: ${c.disallow_cross_boundary !== false ? "Restricted" : "Permitted"}</div>`;
          } else if (cap === "restricted_imports") {
            detailsHtml = `<div class="mono text-[11px] text-[#71717A]"><span style="color: #7E22CE; font-weight: 600;">[Restricted Imports]</span> Restricted: ${(c.restricted_targets || []).join(", ")} | Allowed: ${(c.allowed_importers || []).join(", ") || "(none)"}</div>`;
          }
        } else if (c.type === "forbidden") {
          const src = (c.source_modules || []).join(", ") || "*";
          const tgt = (c.forbidden_modules || []).join(", ") || "*";
          detailsHtml = `<div class="mono text-[11px] text-[#71717A]"><span style="color: var(--color-warning, #D97706);">${src}</span> &rarr; <span style="color: var(--color-err, #DC2626);">${tgt}</span> (as_packages=${c.as_packages ?? false})</div>`;
        } else if (c.type === "layers") {
          const lStr = (c.layers || []).join(" &rarr; ");
          detailsHtml = `<div class="mono text-[11px] text-[#71717A]">${lStr} ${c.closed ? "<span style='color: #4F46E5;'>[Closed]</span>" : ""} ${c.containers ? "(containers=" + c.containers.join(", ") + ")" : ""}</div>`;
        } else if (c.type === "independence") {
          detailsHtml = `<div class="mono text-[11px] text-[#71717A]">Modules: ${(c.modules || []).join(" &bull; ")}</div>`;
        } else if (c.type === "protected") {
          detailsHtml = `<div class="mono text-[11px] text-[#71717A]">Protected: ${(c.packages || []).join(", ")} | Importers: ${(c.allowed_importers || []).join(", ")}</div>`;
        } else if (c.type === "acyclic_siblings") {
          detailsHtml = `<div class="mono text-[11px] text-[#71717A]">Parent: ${c.parent_package} (Recursive: ${c.recursive ?? true})</div>`;
        } else if (c.type === "public_interface") {
          detailsHtml = `<div class="mono text-[11px] text-[#71717A]">Module: ${c.module_path} | Interface: ${(c.public_interface || []).join(", ")}</div>`;
        } else {
          // Custom plugin details display
          const customKeys = Object.keys(c).filter(k => !["name", "type", "description", "severity"].includes(k));
          const customParams = customKeys.map(k => `${k}=${JSON.stringify(c[k])}`).join(", ");
          detailsHtml = `<div class="mono text-[11px] text-[#71717A]"><span style="color: #7E22CE; font-weight: 500;">Parameters:</span> ${customParams || "(default settings)"}</div>`;
        }

        let typeBadge;
        if (isCustomBuilder) {
          typeBadge = `<span style="font-size: 10px; font-weight: 700; text-transform: uppercase; background: #FAF5FF; color: #7E22CE; padding: 2px 6px; border-radius: 4px; border: 1px solid #D8B4FE;">CUSTOM: ${c.capability || 'DECLARATIVE'}</span>`;
        } else if (isBuiltin) {
          typeBadge = `<span style="font-size: 10px; font-weight: 500; text-transform: uppercase; background: #EEF2FF; color: #4F46E5; padding: 2px 6px; border-radius: 4px;">${c.type}</span>`;
        } else {
          typeBadge = `<span style="font-size: 10px; font-weight: 600; text-transform: uppercase; background: #F3E8FF; color: #7E22CE; padding: 2px 6px; border-radius: 4px; border: 1px solid #D8B4FE;">PLUGIN: ${c.type}</span>`;
        }

        return `
          <div class="panel" style="padding: var(--space-4); display: flex; flex-direction: column; gap: var(--space-2); border: 1px solid var(--color-border); background: var(--color-surface);">
            <div style="display: flex; align-items: center; justify-content: space-between;">
              <div style="display: flex; align-items: center; gap: var(--space-2);">
                <span class="mono font-semibold text-sm text-[#09090B]">${escapeHtml(c.name)}</span>
                <span class="status-indicator pass" style="font-size: 11px;">
                  <span class="status-dot"></span> Active
                </span>
                ${typeBadge}
                <span style="font-size: 10px; font-weight: 500; text-transform: uppercase; background: ${c.severity === 'warning' ? '#FEF3C7; color: #D97706' : '#FEE2E2; color: #DC2626'}; padding: 2px 6px; border-radius: 4px;">${escapeHtml(c.severity || 'error')}</span>
              </div>
              <div style="display: flex; gap: var(--space-2);">
                <button class="btn btn-secondary btn-sm btn-edit-contract" data-contract-name="${escapeHtml(c.name)}">Edit</button>
                <button class="btn btn-secondary btn-sm btn-dup-contract" data-contract-name="${escapeHtml(c.name)}">Duplicate</button>
                <button class="btn btn-secondary btn-sm btn-del-contract" data-contract-name="${escapeHtml(c.name)}" style="color: var(--color-err);">Delete</button>
              </div>
            </div>
            ${detailsHtml}
            <div style="font-size: 12px; color: var(--color-text-secondary);">${escapeHtml(c.description || "Enforcing architectural isolation rules.")}</div>
          </div>
        `;
      }).join("");

      listContainer.querySelectorAll(".btn-edit-contract").forEach(btn => {
        btn.addEventListener("click", () => window.editContractItem(btn.getAttribute("data-contract-name")));
      });
      listContainer.querySelectorAll(".btn-dup-contract").forEach(btn => {
        btn.addEventListener("click", () => window.duplicateContractItem(btn.getAttribute("data-contract-name")));
      });
      listContainer.querySelectorAll(".btn-del-contract").forEach(btn => {
        btn.addEventListener("click", () => window.deleteContractItem(btn.getAttribute("data-contract-name")));
      });
    } catch (err) {
      listContainer.innerHTML = `<div style="color: var(--color-err); font-size: 12px;">Failed to load contracts: ${escapeHtml(err.message)}</div>`;
    }
  }

  await loadContracts();
}
