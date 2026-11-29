/**
 * Strict REST API Client for Buttress HTTP Server (/api/v1/*).
 */

async function request(method, path, body = undefined, expectText = false) {
  const opts = {
    method,
    headers: {},
  };

  if (body !== undefined) {
    opts.headers["Content-Type"] = "application/json";
    opts.body = JSON.stringify(body);
  }

  const res = await fetch(path, opts);
  if (!res.ok) {
    let msg = `HTTP ${res.status} (${res.statusText})`;
    try {
      const errData = await res.json();
      msg =
        (errData.error && typeof errData.error === "object" ? errData.error.message : errData.error) ||
        errData.message ||
        msg;
    } catch (_ignore) {
      try {
        const textErr = await res.text();
        if (textErr) msg = textErr;
      } catch (_ignore2) {
        // Keep status message
      }
    }
    const err = new Error(msg);
    err.status = res.status;
    throw err;
  }

  if (expectText) {
    return res.text();
  }
  return res.json();
}

export const API = {
  // Project & Scan
  getProject: () => request("GET", "/api/v1/project"),
  scanProject: (force = false) => request("POST", `/api/v1/scan?force=${force ? "true" : "false"}`),

  // Graph & Modules
  getGraph: (params = {}) => {
    const qs = new URLSearchParams();
    if (params.package && params.package !== "all") qs.set("package", params.package);
    if (params.module) qs.set("module", params.module);
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return request("GET", `/api/v1/graph${suffix}`);
  },
  getModule: (moduleId) => request("GET", `/api/v1/modules/${encodeURIComponent(moduleId)}`),
  getCycles: () => request("GET", "/api/v1/cycles"),
  getHealth: () => request("GET", "/api/v1/health"),

  // Dependencies
  getDependencyPath: (source, target) => {
    const qs = new URLSearchParams({ source, target });
    return request("GET", `/api/v1/dependencies/path?${qs.toString()}`);
  },
  getExternalDependencies: (opts = {}) => {
    const qs = new URLSearchParams({
      include_optional: opts.include_optional === false ? "false" : "true",
      include_dev: opts.include_dev ? "true" : "false",
      strict_conditional: opts.strict_conditional ? "true" : "false",
    });
    return request("GET", `/api/v1/dependencies/external?${qs.toString()}`);
  },

  // Contracts & Policies
  getContracts: () => request("GET", "/api/v1/contracts"),
  getContractTypes: () => request("GET", "/api/v1/contracts/types"),
  auditContracts: () => request("GET", "/api/v1/contracts/audit"),
  createContract: (payload) => request("POST", "/api/v1/contracts", payload),
  updateContract: (name, payload) => request("PUT", `/api/v1/contracts/${encodeURIComponent(name)}`, payload),
  deleteContract: (name) => request("DELETE", `/api/v1/contracts/${encodeURIComponent(name)}`),

  // Violations & Evaluation
  runCheck: () => request("POST", "/api/v1/check"),
  getViolation: (findingId) => request("GET", `/api/v1/violations/${encodeURIComponent(findingId)}`),

  // Remediation & Boundary Sync
  getRemediationRules: () => request("GET", "/api/v1/remediations/rules"),
  getRemediationPlan: (params = {}) => {
    const qs = new URLSearchParams();
    if (params.scope) qs.set("scope", params.scope);
    if (params.file) qs.set("file", params.file);
    if (params.contract) qs.set("contract", params.contract);
    if (params.rule) qs.set("rule", params.rule);
    if (params.include_stale) qs.set("include_stale", "true");
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return request("GET", `/api/v1/remediations/plan${suffix}`);
  },
  getRemediationPreview: (findingId) => request("GET", `/api/v1/remediations/preview/${encodeURIComponent(findingId)}`),
  applyRemediation: (payload) => request("POST", "/api/v1/remediations/apply", payload),
  getRemediationHistory: () => request("GET", "/api/v1/remediations/history"),
  undoRemediation: (txId) => request("POST", "/api/v1/remediations/undo", { tx_id: txId }),
  getSyncPreview: () => request("GET", "/api/v1/sync/preview"),
  applySync: () => request("POST", "/api/v1/sync/apply"),

  // Verification, Baselines & Exports
  getTestImpact: () => request("GET", "/api/v1/test-impact"),
  getBaseline: () => request("GET", "/api/v1/baseline"),
  createBaseline: () => request("POST", "/api/v1/baseline"),
  getBaselineDiff: () => request("GET", "/api/v1/baseline/diff"),
  exportReport: (format = "json") => request("GET", `/api/v1/reports/export?format=${encodeURIComponent(format)}`, undefined, format !== "json"),

  // Settings, Help & About
  getSettings: () => request("GET", "/api/v1/settings"),
  updateSettings: (payload) => request("PUT", "/api/v1/settings", payload),
  getHelpCli: () => request("GET", "/api/v1/help/cli"),
  getAbout: () => request("GET", "/api/v1/about"),
  getLocalDoc: (docId) => request("GET", `/api/v1/docs/${encodeURIComponent(docId)}`),
};
