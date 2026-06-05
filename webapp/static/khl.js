const state = {
  module: "overview",
  filePath: "",
  summary: null,
  byProvince: [],
  byBcvh: [],
};

function qs(id) {
  return document.getElementById(id);
}

function fmtNumber(value) {
  return new Intl.NumberFormat("vi-VN").format(Number(value || 0));
}

function fmtPct(value) {
  if (value === null || value === undefined) return "—";
  return `${(Number(value) * 100).toFixed(1)}%`;
}

async function requestJson(url, options = {}) {
  const response = await fetch(url, options);
  if (response.status === 401) {
    showLogin();
    throw new Error("Unauthorized");
  }
  const contentType = response.headers.get("content-type") || "";
  const payload = contentType.includes("application/json") ? await response.json() : await response.text();
  if (!response.ok) {
    throw new Error(payload.detail || payload || `Request failed: ${url}`);
  }
  return payload;
}

function showLogin(message = "") {
  qs("loginOverlay").classList.add("active");
  qs("loginMessage").textContent = message;
}

function hideLogin() {
  qs("loginOverlay").classList.remove("active");
  qs("loginMessage").textContent = "";
}

async function ensureSession() {
  try {
    await requestJson("/api/session");
  } catch (err) {
    // session endpoint will force login overlay via 401
  }
}

async function doLogin(username, password) {
  await requestJson("/api/session", {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  hideLogin();
}

function buildQuery() {
  const params = new URLSearchParams();
  if (state.filePath) params.set("file_path", state.filePath);
  const query = params.toString();
  return query ? `?${query}` : "";
}

function topPairs(obj, limit = 8) {
  const entries = Object.entries(obj || {});
  entries.sort((a, b) => (b[1] || 0) - (a[1] || 0));
  return entries.slice(0, limit);
}

function renderKpis(summary) {
  const cards = [
    ["Tong buu gui", fmtNumber(summary.total)],
    ["Da phat TC", fmtNumber(summary.delivered)],
    ["Ty le phat TC", fmtPct(summary.delivered_rate)],
    ["Ty le J+3", summary.j3_rate == null ? "—" : fmtPct(summary.j3_rate)],
  ];
  qs("kpiGrid").innerHTML = cards
    .map(
      ([label, value]) => `
    <article class="kpi">
      <div class="kpi-label">${label}</div>
      <div class="kpi-value">${value}</div>
    </article>
  `,
    )
    .join("");
}

function renderPairs(containerId, pairs) {
  qs(containerId).innerHTML = pairs
    .map(
      ([label, value]) => `
    <div class="flex items-center justify-between rounded-2xl border border-slate-200/70 bg-slate-50 px-4 py-3">
      <div class="min-w-0 truncate text-sm font-semibold text-slate-700">${label || "(Blank)"}</div>
      <div class="text-sm font-black text-slate-900">${fmtNumber(value)}</div>
    </div>
  `,
    )
    .join("") || `<div class="rounded-2xl border border-slate-200/70 bg-slate-50 px-4 py-3 text-sm text-slate-500">${state.summary?.warning || "Chưa có dữ liệu."}</div>`;
}

function renderTableRows(rows, labelKey) {
  const tbody = qs("rowsTbody");
  tbody.innerHTML = rows
    .slice(0, 60)
    .map((row) => {
      const label = row[labelKey] || "(Blank)";
      return `
      <tr>
        <td class="px-3 py-2 font-semibold text-slate-700">${label}</td>
        <td class="px-3 py-2 text-slate-700">${fmtNumber(row.total)}</td>
        <td class="px-3 py-2 text-slate-700">${fmtNumber(row.delivered)}</td>
        <td class="px-3 py-2 text-slate-700">${fmtPct(row.delivered_rate)}</td>
        <td class="px-3 py-2 text-slate-700">${row.j3_available ? `${fmtNumber(row.j3_ok)}/${fmtNumber(row.j3_available)}` : "—"}</td>
        <td class="px-3 py-2 text-slate-700">${row.j3_rate == null ? "—" : fmtPct(row.j3_rate)}</td>
        <td class="px-3 py-2 text-slate-700">${row.avg_days_j3 == null ? "—" : Number(row.avg_days_j3).toFixed(2)}</td>
      </tr>
    `;
    })
    .join("") || `<tr><td colspan="7" class="px-3 py-6 text-center text-slate-500">${state.summary?.warning || "Chưa có dữ liệu KHL cho bộ lọc hiện tại."}</td></tr>`;
}

function setModule(module) {
  state.module = module;
  document.querySelectorAll(".module-tab").forEach((btn) => btn.classList.toggle("active", btn.dataset.module === module));

  if (module === "overview" || module === "province") {
    qs("tableTitle").textContent = "Theo tinh";
    qs("colLabel").textContent = "Tinh";
    renderTableRows(state.byProvince, "province");
    qs("tableMeta").textContent = `Top ${Math.min(60, state.byProvince.length)} tinh theo san luong`;
  } else if (module === "bcvh") {
    qs("tableTitle").textContent = "Theo BCVH";
    qs("colLabel").textContent = "BCVH";
    // Map shape to the same table renderer by adding empty fields for J+3 columns
    const rows = state.byBcvh.map((r) => ({ ...r, j3_available: 0, j3_ok: 0, j3_rate: null }));
    renderTableRows(rows, "bcvh");
    qs("tableMeta").textContent = `Top ${Math.min(60, state.byBcvh.length)} BCVH theo san luong`;
  }
}

async function reloadAll() {
  const query = buildQuery();
  const [summary, byProvince, byBcvh] = await Promise.all([
    requestJson(`/api/khl/summary${query}`),
    requestJson(`/api/khl/by-province${query}`),
    requestJson(`/api/khl/by-bcvh${query}`),
  ]);

  state.summary = summary;
  state.byProvince = byProvince.rows || [];
  state.byBcvh = byBcvh.rows || [];

  qs("fileLabel").textContent = summary.file || "KHL.xlsx";
  qs("subTitle").textContent = summary.warning
    ? summary.warning
    : `Tong ${fmtNumber(summary.total)} buu gui, phat TC ${fmtNumber(summary.delivered)} (${fmtPct(summary.delivered_rate)})`;
  qs("statusHint").textContent = `Top ${Math.min(8, Object.keys(summary.status_counts || {}).length)}`;

  renderKpis(summary);
  renderPairs("statusList", topPairs(summary.status_counts, 10));
  renderPairs("healthList", topPairs(summary.bcvh_health_counts, 10));

  setModule(state.module);
}

function wireEvents() {
  document.querySelectorAll(".module-tab").forEach((btn) => {
    btn.addEventListener("click", () => setModule(btn.dataset.module));
  });

  qs("reloadBtn").addEventListener("click", async () => {
    state.filePath = (qs("filePathInput").value || "").trim();
    await reloadAll();
  });

  qs("loginForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    const username = qs("loginUsername").value.trim();
    const password = qs("loginPassword").value;
    try {
      await doLogin(username, password);
      await reloadAll();
    } catch (err) {
      showLogin(err.message || "Dang nhap that bai");
    }
  });
}

async function start() {
  wireEvents();
  await ensureSession();
  await reloadAll();
}

start();
