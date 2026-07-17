import { safeLocalStorageGet } from "./storage.js?v=20260717_allocation_comparison";

async function requestJson(url, options = {}) {
  const response = await fetch(url, options);
  const contentType = response.headers.get("content-type") || "";
  const payload = contentType.includes("application/json") ? await response.json() : await response.text();
  const method = options.method || "GET";
  const debugMode = safeLocalStorageGet("debugApi", "0") === "1";

  if (response.status === 401) {
    const error = new Error("Unauthorized");
    error.code = 401;
    error.endpoint = url;
    error.method = method;
    throw error;
  }

  if (!response.ok) {
    const detail = payload?.detail ?? payload;
    const message = typeof detail === "string"
      ? detail
      : (detail?.message || JSON.stringify(detail || {}));
    const suffix = debugMode ? ` [${method} ${url}]` : "";
    const error = new Error(`HTTP ${response.status}: ${message}${suffix}`);
    error.code = response.status;
    error.endpoint = url;
    error.method = method;
    error.payload = payload;
    throw error;
  }

  return payload;
}

export const api = {
  login(username, password) {
    return requestJson("/api/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, password }),
    });
  },
  logout() {
    return requestJson("/api/logout", { method: "POST" });
  },
  session() {
    return requestJson("/api/session");
  },
  filters(query = "") {
    return requestJson(`/api/filters${query}`);
  },
  overview(query = "") {
    return requestJson(`/api/overview${query}`);
  },
  daily(query = "") {
    return requestJson(`/api/daily${query}`);
  },
  summary(query = "") {
    return requestJson(`/api/summary${query}`);
  },
  mix(query = "") {
    return requestJson(`/api/mix${query}`);
  },
  routes(query = "") {
    return requestJson(`/api/routes${query}`);
  },
  monthlyComparison(query = "") {
    return requestJson(`/api/monthly-comparison${query}`);
  },
  today(query = "") {
    return requestJson(`/api/today${query}`);
  },
  transport(query = "") {
    return requestJson(`/api/transport${query}`);
  },
  collection(query = "") {
    return requestJson(`/api/collection${query}`);
  },
  delivery(query = "") {
    return requestJson(`/api/delivery${query}`);
  },
  laborDirectory(query = "") {
    return requestJson(`/api/labor-directory${query}`);
  },
  attendance530100Labor() {
    return requestJson("/api/attendance/530100/labor");
  },
  attendance530100Template(query = "") {
    return requestJson(`/api/attendance/530100/template${query}`);
  },
  attendance530100(query = "") {
    return requestJson(`/api/attendance/530100${query}`);
  },
  attendance530100Status(query = "") {
    return requestJson(`/api/attendance/530100/status${query}`);
  },
  attendance530100History(query = "") {
    return requestJson(`/api/attendance/530100/history${query}`);
  },
  attendance530100WagePreview(query = "") {
    return requestJson(`/api/attendance/530100/wage-preview${query}`);
  },
  attendance530100AllocationComparison(query = "") {
    return requestJson(`/api/attendance/530100/allocation-comparison${query}`);
  },
  saveAttendance530100(payload) {
    return requestJson("/api/attendance/530100", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
  },
  lockAttendance530100(payload) {
    return requestJson("/api/attendance/530100/lock", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
  },
  unlockAttendance530100(payload) {
    return requestJson("/api/attendance/530100/unlock", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
  },
  downloads(query = "") {
    return requestJson(`/api/downloads${query}`);
  },
  systemInfo(query = "") {
    return requestJson(`/api/system-info${query}`);
  },
  dataStatus(query = "") {
    return requestJson(`/api/data-status${query}`);
  },
  operationsHealth() {
    return requestJson("/api/system/operations-health");
  },
  wages(query = "") {
    return requestJson(`/api/wages${query}`);
  },
  users() {
    return requestJson("/api/users");
  },
  createUser(payload) {
    return requestJson("/api/users", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
  },
  updateUser(username, payload) {
    return requestJson(`/api/users/${encodeURIComponent(username)}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
  },
  deleteUser(username) {
    return requestJson(`/api/users/${encodeURIComponent(username)}`, {
      method: "DELETE",
    });
  },
};
