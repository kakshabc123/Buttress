/**
 * Central State Store
 */
class StateStore {
  constructor() {
    this.state = {
      project: null,
      graph: null,
      activeView: "overview",
      selectedModule: null,
      selectedModuleDetails: null,
      contracts: [],
      checkResults: null,
      cycles: [],
      isScanning: false,
    };
    this.listeners = new Set();
  }

  get(key) {
    return this.state[key];
  }

  set(updates) {
    this.state = { ...this.state, ...updates };
    this.notify();
  }

  subscribe(listener) {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  }

  notify() {
    for (const listener of this.listeners) {
      try {
        listener(this.state);
      } catch (e) {
        console.error("State listener error:", e);
      }
    }
  }
}

export const store = new StateStore();

export function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

