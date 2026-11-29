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
          <img src="/img/logo.png" alt="Buttress logo" class="about-logo-img">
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
