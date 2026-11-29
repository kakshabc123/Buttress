/**
 * Settings > About Subsection — Verified Product, Runtime Version & Developer Metadata.
 */
import { API } from "../core/api.js";
import { escapeHtml } from "../core/dom.js";

export async function renderAboutSection(host, { isStale }) {
  host.innerHTML = `<div class="text-muted">Loading product metadata…</div>`;

  const data = await API.getAbout();
  if (isStale()) return;

  const prod = data.product || {};
  const dev = data.developer || {};
  const docs = data.docs || [];

  host.innerHTML = `
    <div>
      <div class="about-brand-header">
        <div class="about-logo-mark" aria-hidden="true">
          <svg viewBox="0 0 20 20" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
            <rect x="2.5" y="2.5" width="6" height="6" rx="1"></rect>
            <rect x="11.5" y="2.5" width="6" height="6" rx="1"></rect>
            <rect x="7" y="11.5" width="6" height="6" rx="1"></rect>
            <path d="M5.5 8.5v1.5h9V8.5M10 10v1.5"></path>
          </svg>
        </div>
        <div>
          <h2 class="page-title" style="font-size:17px;">${escapeHtml(prod.name || "Buttress")}</h2>
          <p class="page-subtitle" style="margin-top:2px;">${escapeHtml(prod.description || "")}</p>
        </div>
      </div>

      <div style="margin-bottom:20px;">
        <div class="settings-section-title">Product &amp; Runtime Information</div>
        <div class="kv-list">
          <div class="kv-row"><span class="kv-key">Application Version</span><span class="kv-val mono">${escapeHtml(prod.version || "—")}</span></div>
          <div class="kv-row"><span class="kv-key">CLI Version</span><span class="kv-val mono">${escapeHtml(prod.cli_version || "—")}</span></div>
          <div class="kv-row"><span class="kv-key">Supported Python</span><span class="kv-val mono">${escapeHtml(prod.requires_python || "—")}</span></div>
          <div class="kv-row"><span class="kv-key">License</span><span class="kv-val">${escapeHtml(prod.license || "Apache-2.0")}</span></div>
          ${prod.git_commit ? `<div class="kv-row"><span class="kv-key">Git Commit</span><span class="kv-val mono">${escapeHtml(prod.git_commit)}</span></div>` : ""}
          ${
            prod.repository_url
              ? `<div class="kv-row"><span class="kv-key">Repository</span><span class="kv-val"><a class="mono" style="text-decoration:underline;" href="${escapeHtml(prod.repository_url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(prod.repository_url)}</a></span></div>`
              : ""
          }
          ${
            docs[0]
              ? `<div class="kv-row"><span class="kv-key">Documentation</span><span class="kv-val"><a class="mono" style="text-decoration:underline;" href="${escapeHtml(docs[0].github_url)}" target="_blank" rel="noopener noreferrer">README &amp; Architecture Docs</a></span></div>`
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
              ? `<div class="kv-row"><span class="kv-key">Email</span><span class="kv-val"><a class="mono" style="text-decoration:underline;" href="mailto:${escapeHtml(dev.email)}">${escapeHtml(dev.email)}</a></span></div>`
              : ""
          }
          ${
            dev.github_url
              ? `<div class="kv-row"><span class="kv-key">GitHub</span><span class="kv-val"><a class="mono" style="text-decoration:underline;" href="${escapeHtml(dev.github_url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(dev.github_url)}</a></span></div>`
              : ""
          }
          ${
            dev.linkedin_url
              ? `<div class="kv-row"><span class="kv-key">LinkedIn</span><span class="kv-val"><a class="mono" style="text-decoration:underline;" href="${escapeHtml(dev.linkedin_url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(dev.linkedin_url)}</a></span></div>`
              : ""
          }
        </div>
      </div>
    </div>
  `;
}
