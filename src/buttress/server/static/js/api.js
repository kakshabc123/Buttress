/**
 * Buttress Local HTTP API Client
 */
export const API = {
  async getProject() {
    const res = await fetch("/api/v1/project");
    if (!res.ok) throw new Error(`Failed to load project: ${res.statusText}`);
    return await res.json();
  },

  async triggerScan(force = false) {
    const res = await fetch(`/api/v1/scan?force=${force}`, { method: "POST" });
    if (!res.ok) throw new Error(`Scan failed: ${res.statusText}`);
    return await res.json();
  },

  async getGraph(params = {}) {
    const query = new URLSearchParams(params).toString();
    const res = await fetch(`/api/v1/graph?${query}`);
    if (!res.ok) throw new Error(`Failed to load graph: ${res.statusText}`);
    return await res.json();
  },

  async getModuleDetails(moduleId) {
    const res = await fetch(`/api/v1/modules/${encodeURIComponent(moduleId)}`);
    if (!res.ok) throw new Error(`Failed to load module: ${res.statusText}`);
    return await res.json();
  },

  async getCycles() {
    const res = await fetch("/api/v1/cycles");
    if (!res.ok) throw new Error(`Failed to load cycles: ${res.statusText}`);
    return await res.json();
  },

  async getContracts() {
    const res = await fetch("/api/v1/contracts");
    if (!res.ok) throw new Error(`Failed to load contracts: ${res.statusText}`);
    return await res.json();
  },

  async getContractTypes() {
    const res = await fetch("/api/v1/contracts/types");
    if (!res.ok) throw new Error(`Failed to load contract types: ${res.statusText}`);
    return await res.json();
  },

  async auditContracts() {
    const res = await fetch("/api/v1/contracts/audit");
    if (!res.ok) throw new Error(`Failed to audit contracts: ${res.statusText}`);
    return await res.json();
  },

  async checkExternalDependencies(params = {}) {
    const query = new URLSearchParams(params).toString();
    const res = await fetch(`/api/v1/dependencies/external?${query}`);
    if (!res.ok) throw new Error(`Failed to check external dependencies: ${res.statusText}`);
    return await res.json();
  },

  async getDependencyPath(source, target) {
    const query = new URLSearchParams({ source, target }).toString();
    const res = await fetch(`/api/v1/dependencies/path?${query}`);
    if (!res.ok) throw new Error(`Failed to find dependency path: ${res.statusText}`);
    return await res.json();
  },

  async createContract(contractData) {
    const res = await fetch("/api/v1/contracts", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(contractData),
    });
    if (!res.ok) throw new Error(`Failed to create contract: ${res.statusText}`);
    return await res.json();
  },

  async updateContract(contractName, contractData) {
    const res = await fetch(`/api/v1/contracts/${encodeURIComponent(contractName)}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(contractData),
    });
    if (!res.ok) throw new Error(`Failed to update contract: ${res.statusText}`);
    return await res.json();
  },

  async deleteContract(contractName) {
    const res = await fetch(`/api/v1/contracts/${encodeURIComponent(contractName)}`, {
      method: "DELETE",
    });
    if (!res.ok) throw new Error(`Failed to delete contract: ${res.statusText}`);
    return await res.json();
  },

  async getViolationDetails(findingId) {
    const res = await fetch(`/api/v1/violations/${encodeURIComponent(findingId)}`);
    if (!res.ok) throw new Error(`Failed to load violation details: ${res.statusText}`);
    return await res.json();
  },

  async runCheck() {
    const res = await fetch("/api/v1/check", { method: "POST" });
    if (!res.ok) throw new Error(`Check failed: ${res.statusText}`);
    return await res.json();
  },

  async getBaseline() {
    const res = await fetch("/api/v1/baseline");
    if (!res.ok) throw new Error(`Failed to load baseline: ${res.statusText}`);
    return await res.json();
  },

  async createBaseline() {
    const res = await fetch("/api/v1/baseline", { method: "POST" });
    if (!res.ok) throw new Error(`Failed to create baseline: ${res.statusText}`);
    return await res.json();
  },

  async getBaselineDiff() {
    const res = await fetch("/api/v1/baseline/diff");
    if (!res.ok) throw new Error(`Failed to load baseline diff: ${res.statusText}`);
    return await res.json();
  },

  async getSyncPreview() {
    const res = await fetch("/api/v1/sync/preview");
    if (!res.ok) throw new Error(`Failed to load sync preview: ${res.statusText}`);
    return await res.json();
  },

  async applySync() {
    const res = await fetch("/api/v1/sync/apply", { method: "POST" });
    if (!res.ok) throw new Error(`Failed to apply sync: ${res.statusText}`);
    return await res.json();
  },

  async getTestImpact() {
    const res = await fetch("/api/v1/test-impact");
    if (!res.ok) throw new Error(`Failed to load test impact: ${res.statusText}`);
    return await res.json();
  },

  async getHealth() {
    const res = await fetch("/api/v1/health");
    if (!res.ok) throw new Error(`Failed to load health: ${res.statusText}`);
    return await res.json();
  },

  getReportExportUrl(format = "json") {
    return `/api/v1/reports/export?format=${encodeURIComponent(format)}`;
  },

  async getRemediationRules() {
    const res = await fetch("/api/v1/remediations/rules");
    if (!res.ok) throw new Error(`Failed to load remediation rules: ${res.statusText}`);
    return await res.json();
  },

  async getRemediationPlan(params = {}) {
    const query = new URLSearchParams(params).toString();
    const res = await fetch(`/api/v1/remediations/plan?${query}`);
    if (!res.ok) throw new Error(`Failed to load remediation plan: ${res.statusText}`);
    return await res.json();
  },

  async getRemediationPreview(findingId) {
    const res = await fetch(`/api/v1/remediations/preview/${encodeURIComponent(findingId)}`);
    if (!res.ok) throw new Error(`Failed to load remediation preview: ${res.statusText}`);
    return await res.json();
  },

  async applyRemediation(payload = {}) {
    const res = await fetch("/api/v1/remediations/apply", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      const errData = await res.json().catch(() => ({}));
      throw new Error(errData.error?.message || `Failed to apply remediation: ${res.statusText}`);
    }
    return await res.json();
  },

  async getRemediationHistory() {
    const res = await fetch("/api/v1/remediations/history");
    if (!res.ok) throw new Error(`Failed to load remediation history: ${res.statusText}`);
    return await res.json();
  },

  async undoRemediation(txId) {
    const res = await fetch("/api/v1/remediations/undo", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ tx_id: txId }),
    });
    if (!res.ok) {
      const errData = await res.json().catch(() => ({}));
      throw new Error(errData.error?.message || `Failed to undo remediation: ${res.statusText}`);
    }
    return await res.json();
  }
};


