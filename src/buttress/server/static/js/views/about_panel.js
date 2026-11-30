/**
 * Settings > About Subsection — Verified Product, Runtime Version & Developer Metadata.
 */
import { API } from "../core/api.js";
import { escapeHtml } from "../core/dom.js";

export async function renderAboutSection(host, { isStale }) {
  host.innerHTML = `<div class="text-muted">Loading product metadata…</div>`;

  let data;
  try {
    data = await API.getAbout();
  } catch (err) {
    if (isStale()) return;
    host.innerHTML = `<div class="panel-surface panel-body text-err">Failed to load product metadata: ${escapeHtml(err?.message || "Unknown error")}</div>`;
    return;
  }
  if (isStale()) return;

  const prod = data.product || {};
  const dev = data.developer || {};
  const ghIcon = `<svg viewBox="0 0 16 16" width="13" height="13" fill="currentColor" aria-hidden="true"><path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27s1.36.09 2 .27c1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.01 8.01 0 0 0 16 8c0-4.42-3.58-8-8-8Z"/></svg>`;
  const mailIcon = `<svg viewBox="0 0 16 16" width="13" height="13" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="1.5" y="3" width="13" height="10" rx="1.5"/><path d="M2 4l6 4.5L14 4"/></svg>`;
  const shortUrl = (url) => String(url || "").replace(/^https?:\/\//, "");

  host.innerHTML = `
    <div>
      <div class="about-brand-header">
        <div class="about-logo-mark" aria-hidden="true">
          <img src="/img/logo.png" alt="Buttress logo" class="about-logo-img">
        </div>
        <div>
          <h2 class="page-title" style="font-size:17px;">${escapeHtml(prod.name || "Buttress")}</h2>
          <p class="page-subtitle" style="margin-top:2px;">${escapeHtml(prod.description || "")}</p>
        </div>
      </div>

      <div style="margin-bottom:20px;">
        <div class="settings-section-title">Product</div>
        <div class="kv-list">
          <div class="kv-row"><span class="kv-key">Version</span><span class="kv-val mono">${escapeHtml(prod.version || "—")}</span></div>
          <div class="kv-row"><span class="kv-key">Python</span><span class="kv-val mono">${escapeHtml(prod.requires_python || "—")}</span></div>
          <div class="kv-row"><span class="kv-key">License</span><span class="kv-val">${escapeHtml(prod.license || "MIT")}</span></div>
          ${
            prod.repository_url
              ? `<div class="kv-row"><span class="kv-key">Repository</span><span class="kv-val"><a class="mono" style="display:inline-flex; align-items:center; gap:6px; text-decoration:underline;" href="${escapeHtml(prod.repository_url)}" target="_blank" rel="noopener noreferrer">${ghIcon}<span>${escapeHtml(shortUrl(prod.repository_url))}</span></a></span></div>`
              : ""
          }
          ${
            prod.repository_url
              ? `<div class="kv-row"><span class="kv-key">Docs</span><span class="kv-val"><a class="mono" style="display:inline-flex; align-items:center; gap:6px; text-decoration:underline;" href="${escapeHtml(prod.repository_url)}#documentation" target="_blank" rel="noopener noreferrer">${ghIcon}<span>Documentation</span></a></span></div>`
              : ""
          }
        </div>
      </div>

      <div>
        <div class="settings-section-title">Developer</div>
        <div class="kv-list">
          ${dev.name ? `<div class="kv-row"><span class="kv-key">Author</span><span class="kv-val">${escapeHtml(dev.name)}</span></div>` : ""}
          ${
            dev.email
              ? `<div class="kv-row"><span class="kv-key">Email</span><span class="kv-val"><a class="mono" style="display:inline-flex; align-items:center; gap:6px; text-decoration:underline;" href="mailto:${escapeHtml(dev.email)}">${mailIcon}<span>${escapeHtml(dev.email)}</span></a></span></div>`
              : ""
          }
          ${
            dev.github_url
              ? `<div class="kv-row"><span class="kv-key">GitHub</span><span class="kv-val"><a class="mono" style="display:inline-flex; align-items:center; gap:6px; text-decoration:underline;" href="${escapeHtml(dev.github_url)}" target="_blank" rel="noopener noreferrer">${ghIcon}<span>${escapeHtml(shortUrl(dev.github_url))}</span></a></span></div>`
              : ""
          }
          ${
            dev.linkedin_url
              ? `<div class="kv-row"><span class="kv-key">LinkedIn</span><span class="kv-val"><a class="mono" style="text-decoration:underline;" href="${escapeHtml(dev.linkedin_url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(shortUrl(dev.linkedin_url))}</a></span></div>`
              : ""
          }
        </div>
      </div>
    </div>
  `;
}
