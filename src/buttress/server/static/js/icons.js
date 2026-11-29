/**
 * Minimal 1.5px stroke monochrome SVG icons for Buttress UI 2.0.
 */
const ICONS = {
  overview: `<svg viewBox="0 0 18 18" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><rect x="2.5" y="2.5" width="5" height="5" rx="1"/><rect x="10.5" y="2.5" width="5" height="5" rx="1"/><rect x="2.5" y="10.5" width="5" height="5" rx="1"/><rect x="10.5" y="10.5" width="5" height="5" rx="1"/></svg>`,
  architecture: `<svg viewBox="0 0 18 18" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="9" cy="4" r="2"/><circle cx="4" cy="13.5" r="2"/><circle cx="14" cy="13.5" r="2"/><path d="M7.8 5.6L5.1 11.7M10.2 5.6l2.7 6.1M6 13.5h6"/></svg>`,
  dependencies: `<svg viewBox="0 0 18 18" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M3 5h8M9 3l2 2-2 2M15 13H7M9 11l-2 2 2 2"/></svg>`,
  inspector: `<svg viewBox="0 0 18 18" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="8" cy="8" r="4.5"/><path d="M11.5 11.5L15 15M8 6v4M6 8h4"/></svg>`,
  contracts: `<svg viewBox="0 0 18 18" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M4.5 2.5h6.5L14.5 6v9.5a1 1 0 0 1-1 1h-9a1 1 0 0 1-1-1v-12a1 1 0 0 1 1-1z"/><path d="M11 2.5V6h3.5M6.5 9.5h5M6.5 12.5h3.5"/></svg>`,
  violations: `<svg viewBox="0 0 18 18" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M9 2.75L15.75 14.5H2.25L9 2.75z"/><path d="M9 7v3.5M9 12.5h.01"/></svg>`,
  remediation: `<svg viewBox="0 0 18 18" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M11.8 3.2a3.3 3.3 0 0 0-4.4 4.4L3.2 11.8a1.4 1.4 0 1 0 2 2l4.2-4.2a3.3 3.3 0 0 0 4.4-4.4L12 7l-1.5-1.5 1.3-2.3z"/></svg>`,
  impact: `<svg viewBox="0 0 18 18" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M3 14.5h12M5 11.5V7.5M9 11.5V4M13 11.5V9"/></svg>`,
  baselines: `<svg viewBox="0 0 18 18" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="5" cy="4.5" r="1.5"/><circle cx="5" cy="13.5" r="1.5"/><circle cx="13" cy="7.5" r="1.5"/><path d="M5 6v6M6.5 4.5h3a2 2 0 0 1 2 2v1"/></svg>`,
  reports: `<svg viewBox="0 0 18 18" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M9 3v8M6 8l3 3 3-3M3.5 13v1.5a1 1 0 0 0 1 1h9a1 1 0 0 0 1-1V13"/></svg>`,
  settings: `<svg viewBox="0 0 18 18" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="9" cy="9" r="2.25"/><path d="M14.5 9a5.5 5.5 0 0 0-.08-.93l1.38-1.08-1.3-2.25-1.66.44a5.53 5.53 0 0 0-1.6-.93L10.8 2.5H8.2l-.44 1.75c-.58.2-1.12.52-1.6.93l-1.66-.44-1.3 2.25 1.38 1.08a5.5 5.5 0 0 0 0 1.86l-1.38 1.08 1.3 2.25 1.66-.44c.48.41 1.02.73 1.6.93l.44 1.75h2.6l.44-1.75c.58-.2 1.12-.52 1.6-.93l1.66.44 1.3-2.25-1.38-1.08c.05-.3.08-.61.08-.93z" transform="translate(-0.5, 0)"/></svg>`,
};

export function renderIcon(name) {
  return ICONS[name] || "";
}

export function hydrateSidebarIcons() {
  document.querySelectorAll(".nav-icon[data-icon]").forEach((el) => {
    const iconName = el.getAttribute("data-icon");
    if (iconName && ICONS[iconName]) {
      el.innerHTML = ICONS[iconName];
    }
  });
}
