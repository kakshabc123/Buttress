import { escapeHtml } from "../state.js";

/**
 * Module Inspector Panel Component
 */
export function updateInspector(panelElement, moduleData) {
  if (!moduleData) {
    panelElement.innerHTML = `
      <div class="inspector-header">
        <span>Module Inspector</span>
        <span class="text-xs text-[#71717A]">None Selected</span>
      </div>
      <div class="inspector-body">
        <p class="text-xs text-[#71717A]">Click any module in the graph or dependency table to inspect incoming and outgoing couplings.</p>
      </div>
    `;
    return;
  }

  const { module_id, file_path, in_cycle, afferent_ca, efferent_ce, instability, direct_imports, direct_dependents } = moduleData;
  const statusCls = in_cycle ? "err" : "pass";
  const statusLabel = in_cycle ? "In Cycle" : "Acyclic";

  panelElement.innerHTML = `
    <div class="inspector-header">
      <span>Module Inspector</span>
      <span class="status-indicator ${statusCls}">
        <span class="status-dot"></span> ${statusLabel}
      </span>
    </div>
    <div class="inspector-body">
      <div>
        <div class="text-[11px] text-[#71717A] uppercase font-semibold">Module ID</div>
        <div class="mono text-xs font-semibold text-[#09090B] mt-0.5 break-all">${escapeHtml(module_id)}</div>
      </div>

      <div>
        <div class="text-[11px] text-[#71717A] uppercase font-semibold">Source File</div>
        <div class="mono text-xs text-[#52525B] mt-0.5 break-all">${escapeHtml(file_path || "Dynamic or Package")}</div>
      </div>

      <div class="border-t border-[#E4E4E7] pt-3">
        <div class="text-[11px] text-[#71717A] uppercase font-semibold mb-2">Coupling Metrics</div>
        <div class="grid grid-cols-2 gap-2 text-center">
          <div class="border border-[#E4E4E7] rounded bg-[#FFFFFF] p-2">
            <div class="text-[10px] text-[#71717A] uppercase font-medium">Afferent (Ca)</div>
            <div class="text-lg font-semibold mono text-[#09090B] mt-0.5">${afferent_ca}</div>
          </div>
          <div class="border border-[#E4E4E7] rounded bg-[#FFFFFF] p-2">
            <div class="text-[10px] text-[#71717A] uppercase font-medium">Efferent (Ce)</div>
            <div class="text-lg font-semibold mono text-[#09090B] mt-0.5">${efferent_ce}</div>
          </div>
        </div>
        <div class="text-[11px] text-[#71717A] mt-2 flex items-center justify-between">
          <span>Instability Index (I):</span>
          <span class="mono font-semibold text-[#09090B]">${instability}</span>
        </div>
      </div>

      <div class="border-t border-[#E4E4E7] pt-3">
        <div class="text-[11px] text-[#71717A] uppercase font-semibold mb-1">Direct Imports (${direct_imports.length})</div>
        <div class="max-h-36 overflow-y-auto space-y-1 text-xs mono text-[#52525B]">
          ${direct_imports.length > 0 ? direct_imports.map(i => `<div>&bull; ${escapeHtml(i)}</div>`).join("") : "<div class='text-[#71717A]'>None (Leaf module)</div>"}
        </div>
      </div>

      <div class="border-t border-[#E4E4E7] pt-3">
        <div class="text-[11px] text-[#71717A] uppercase font-semibold mb-1">Dependents (${direct_dependents.length})</div>
        <div class="max-h-36 overflow-y-auto space-y-1 text-xs mono text-[#52525B]">
          ${direct_dependents.length > 0 ? direct_dependents.map(d => `<div>&bull; ${escapeHtml(d)}</div>`).join("") : "<div class='text-[#71717A]'>None (Top-level entry)</div>"}
        </div>
      </div>
    </div>
  `;
}

