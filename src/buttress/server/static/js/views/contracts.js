/**
 * Contracts & Policies View Controller
 * Supports viewing, creating, editing, deleting, and testing architectural contracts.
 * Enforces real configuration persistence to buttress.toml with custom plugin support.
 */
import { API } from "../api.js";

export async function renderContracts(container) {
  let loadedContracts = [];
  let availableTypes = [];

  container.innerHTML = `
    <div style="display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: var(--space-3);">
      <div class="page-header">
        <h1 class="page-title">Architectural Contracts & Policies</h1>
        <p class="page-description">Enforced layer hierarchies, prohibited dependencies, and custom plugin contracts persisted in buttress.toml.</p>
      </div>
      <div style="display: flex; gap: var(--space-2);">
        <button id="btn-toggle-new-contract" class="btn btn-secondary">New Contract</button>
        <button id="btn-run-check" class="btn btn-primary">Run Architecture Check</button>
      </div>
    </div>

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
            <input type="text" id="contract-name" class="input mono" style="width: 100%;" placeholder="e.g. StrictLayers" required>
          </div>
          <div>
            <label style="font-size: 11px; font-weight: 600; text-transform: uppercase; color: var(--color-text-muted); display: block; margin-bottom: 4px;">Contract Type</label>
            <select id="contract-type" class="select" style="width: 100%;">
              <option value="forbidden">Forbidden (Prohibit dependencies between modules)</option>
              <option value="layers">Layers (Strict top-to-bottom hierarchy)</option>
              <option value="independence">Independence (Mutual isolation between modules)</option>
              <option value="protected">Protected (Restrict internal package access)</option>
              <option value="acyclic_siblings">Acyclic Siblings (Prevent sibling cyclic dependencies)</option>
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

  // Load contract types dynamically from API
  try {
    const typesRes = await API.getContractTypes();
    availableTypes = typesRes.types || [];
    if (availableTypes.length > 0) {
      typeSelect.innerHTML = availableTypes.map(t => {
        const badge = t.is_builtin ? "" : " [Custom Plugin]";
        return `<option value="${t.contract_type}">${t.contract_type}${badge} - ${t.description || t.class_name}</option>`;
      }).join("");
    }
  } catch (err) {
    console.warn("Could not load dynamic contract types:", err);
  }

  function renderDynamicFields(type, existing = {}) {
    const meta = availableTypes.find(t => t.contract_type === type);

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
    renderDynamicFields(typeSelect.value);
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

    if (type === "forbidden") {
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
    } else {
      // Gather inputs for custom contract fields
      const customInputs = dynamicFields.querySelectorAll(".custom-field-input");
      customInputs.forEach(input => {
        const fieldName = input.getAttribute("data-field");
        let val = input.value.trim();
        // Try parsing number or boolean if applicable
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
      await API.createContract(payload);
      panel.style.display = "none";
      document.getElementById("create-contract-form").reset();
      await loadContracts();
    } catch (err) {
      alert(`Failed to save contract: ${err.message}`);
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
    document.getElementById("contract-name").disabled = true; // Key identifier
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
            <p class="empty-state-desc" style="font-size: 12px; color: var(--color-text-muted); max-width: 500px; margin: 0 auto;">No boundary rules are currently defined in buttress.toml. Click 'New Contract' above to enforce layer hierarchies, forbidden dependencies, or custom plugin contracts.</p>
          </div>
        `;
        return;
      }

      listContainer.innerHTML = loadedContracts.map(c => {
        const typeMeta = availableTypes.find(t => t.contract_type === c.type);
        const isBuiltin = typeMeta ? typeMeta.is_builtin : ["forbidden", "layers", "independence", "protected", "acyclic_siblings", "module_policy", "public_interface"].includes(c.type);

        let detailsHtml = "";
        if (c.type === "forbidden") {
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
        } else {
          // Custom plugin details display
          const customKeys = Object.keys(c).filter(k => !["name", "type", "description", "severity"].includes(k));
          const customParams = customKeys.map(k => `${k}=${JSON.stringify(c[k])}`).join(", ");
          detailsHtml = `<div class="mono text-[11px] text-[#71717A]"><span style="color: #7E22CE; font-weight: 500;">Parameters:</span> ${customParams || "(default settings)"}</div>`;
        }

        const typeBadge = isBuiltin
          ? `<span style="font-size: 10px; font-weight: 500; text-transform: uppercase; background: #EEF2FF; color: #4F46E5; padding: 2px 6px; border-radius: 4px;">${c.type}</span>`
          : `<span style="font-size: 10px; font-weight: 600; text-transform: uppercase; background: #F3E8FF; color: #7E22CE; padding: 2px 6px; border-radius: 4px; border: 1px solid #D8B4FE;">PLUGIN: ${c.type}</span>`;

        return `
          <div class="panel" style="padding: var(--space-4); display: flex; flex-direction: column; gap: var(--space-2); border: 1px solid var(--color-border); background: var(--color-surface);">
            <div style="display: flex; align-items: center; justify-content: space-between;">
              <div style="display: flex; align-items: center; gap: var(--space-2);">
                <span class="mono font-semibold text-sm text-[#09090B]">${c.name}</span>
                <span class="status-indicator pass" style="font-size: 11px;">
                  <span class="status-dot"></span> Active
                </span>
                ${typeBadge}
                <span style="font-size: 10px; font-weight: 500; text-transform: uppercase; background: ${c.severity === 'warning' ? '#FEF3C7; color: #D97706' : '#FEE2E2; color: #DC2626'}; padding: 2px 6px; border-radius: 4px;">${c.severity || 'error'}</span>
              </div>
              <div style="display: flex; gap: var(--space-2);">
                <button class="btn btn-secondary btn-sm" onclick="window.editContractItem('${c.name}')">Edit</button>
                <button class="btn btn-secondary btn-sm" onclick="window.deleteContractItem('${c.name}')" style="color: var(--color-err);">Delete</button>
              </div>
            </div>
            ${detailsHtml}
            <div style="font-size: 12px; color: var(--color-text-secondary);">${c.description || "Enforcing architectural isolation rules."}</div>
          </div>
        `;
      }).join("");
    } catch (err) {
      listContainer.innerHTML = `<div style="color: var(--color-err); font-size: 12px;">Failed to load contracts: ${err.message}</div>`;
    }
  }

  await loadContracts();
}
