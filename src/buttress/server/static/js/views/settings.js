/**
 * Project Settings & Configuration View Controller
 */
import { store } from "../state.js";

export async function renderSettings(container) {
  const project = store.get("project");
  if (!project) return;

  container.innerHTML = `
    <div class="page-header">
      <h1 class="page-title">Project Configuration & Environment Settings</h1>
      <p class="page-description">Inspect active configuration settings, 5-level precedence resolution, and analysis parameters.</p>
    </div>

    <div class="panel">
      <div class="panel-header">
        <span>Active Configuration Parameters</span>
        <span class="mono text-[11px] font-normal">buttress.toml / pyproject.toml</span>
      </div>
      <table class="table">
        <tbody>
          <tr>
            <td style="width: 240px; font-weight: 500; color: var(--color-text-primary);">Project Name</td>
            <td class="mono font-semibold">${project.project_name}</td>
          </tr>
          <tr>
            <td style="font-weight: 500; color: var(--color-text-primary);">Root Directory</td>
            <td class="mono">${project.project_root}</td>
          </tr>
          <tr>
            <td style="font-weight: 500; color: var(--color-text-primary);">Configured Source Roots</td>
            <td class="mono">${project.source_roots.join(", ")}</td>
          </tr>
          <tr>
            <td style="font-weight: 500; color: var(--color-text-primary);">Metadata Caching</td>
            <td class="mono">${project.cache_enabled ? "Enabled (SQLite WAL Mode)" : "Disabled"}</td>
          </tr>
        </tbody>
      </table>
    </div>

    <div class="panel">
      <div class="panel-header">
        <span>Configuration Precedence Hierarchy</span>
      </div>
      <div style="padding: var(--space-4); font-size: 12px; color: var(--color-text-secondary); line-height: 1.6;" class="space-y-2">
        <p>Buttress evaluates configuration across five strict precedence levels (highest to lowest priority):</p>
        <ol class="list-decimal list-inside space-y-1 mono text-xs text-[#09090B]">
          <li>CLI Options & Flags (e.g. --project-root, --format)</li>
          <li>Environment Variables (BUTTRESS_*)</li>
          <li>Configuration Profiles (--profile ci / dev)</li>
          <li>Project Configuration File (buttress.toml / pyproject.toml)</li>
          <li>Built-in Architectural Defaults</li>
        </ol>
      </div>
    </div>
  `;
}

