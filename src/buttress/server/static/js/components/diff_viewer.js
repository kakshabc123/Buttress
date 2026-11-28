/**
 * Reusable Unified AST Code Diff Renderer (Monochrome + subtle +/- semantic highlights).
 */
import { escapeHtml } from "../core/dom.js";

export function renderDiffViewerHtml(proposal) {
  if (!proposal) {
    return `
      <div class="diff-shell">
        <div class="empty-state">
          <div class="empty-state-title">Select a Remediation Proposal</div>
          <p class="empty-state-desc">Choose any suggested architectural fix on the left to inspect its AST diff preview and file impact.</p>
        </div>
      </div>
    `;
  }

  const diff = proposal.diff;
  const added = diff?.added_lines ?? 0;
  const removed = diff?.removed_lines ?? 0;
  const rawUnified = diff?.unified_diff || "";

  let linesHtml = "";
  if (rawUnified.trim()) {
    let lineCursor = 1;
    linesHtml = rawUnified.split("\n").map((line) => {
      if (line.startsWith("@@")) {
        const match = line.match(/\+(\d+)/);
        if (match) lineCursor = parseInt(match[1], 10);
        return `
          <div class="diff-line diff-hunk">
            <span class="diff-line-num">…</span>
            <span class="diff-line-sigil"></span>
            <span class="diff-line-code">${escapeHtml(line)}</span>
          </div>
        `;
      }
      if (line.startsWith("+++") || line.startsWith("---")) {
        return `
          <div class="diff-line diff-hunk">
            <span class="diff-line-num"></span>
            <span class="diff-line-sigil"></span>
            <span class="diff-line-code">${escapeHtml(line)}</span>
          </div>
        `;
      }
      if (line.startsWith("+")) {
        const num = lineCursor++;
        return `
          <div class="diff-line diff-add">
            <span class="diff-line-num">${num}</span>
            <span class="diff-line-sigil">+</span>
            <span class="diff-line-code">${escapeHtml(line.slice(1))}</span>
          </div>
        `;
      }
      if (line.startsWith("-")) {
        return `
          <div class="diff-line diff-del">
            <span class="diff-line-num"></span>
            <span class="diff-line-sigil">-</span>
            <span class="diff-line-code">${escapeHtml(line.slice(1))}</span>
          </div>
        `;
      }
      const num = lineCursor++;
      const text = line.startsWith(" ") ? line.slice(1) : line;
      return `
        <div class="diff-line">
          <span class="diff-line-num">${num}</span>
          <span class="diff-line-sigil"> </span>
          <span class="diff-line-code">${escapeHtml(text)}</span>
        </div>
      `;
    }).join("");
  } else {
    linesHtml = `
      <div class="empty-state">
        <div class="empty-state-title">Manual Refactoring Required</div>
        <p class="empty-state-desc">${escapeHtml(proposal.blocked_reason || proposal.explanation || "No automatic source rewrite diff generated for this finding.")}</p>
      </div>
    `;
  }

  return `
    <div class="diff-shell">
      <div class="diff-toolbar">
        <div class="truncate">
          <span class="diff-file-path">${escapeHtml(proposal.file_path || proposal.rule_name || "No file path")}</span>
        </div>
        <div class="diff-stats">
          <span class="text-pass">+${added}</span>
          <span class="text-err">-${removed}</span>
          <span class="text-muted">Safety: ${escapeHtml(proposal.safety || "safe")}</span>
        </div>
      </div>
      <div class="diff-body">${linesHtml}</div>
    </div>
  `;
}
