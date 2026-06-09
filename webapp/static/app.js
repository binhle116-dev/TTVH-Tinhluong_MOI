const state = {
  auth: null,
  day: "",
  shift: "",
  activeModule: "overview",
  filters: null,
  overview: null,
  summary: null,
  daily: [],
  mix: null,
  routes: [],
  staff: null,
  files: [],
};

function fmtNumber(value) {
  return new Intl.NumberFormat("vi-VN").format(Number(value || 0));
}

function qs(id) {
  return document.getElementById(id);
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

function buildQuery(includeShift = true) {
  const params = new URLSearchParams();
  if (state.day) params.set("day", state.day);
  if (includeShift && state.shift) params.set("shift", state.shift);
  return params.toString() ? `?${params.toString()}` : "";
}

function renderFilterStatus() {
  const summary = state.summary;
  qs("filterStatus").textContent = summary.scope_label;
  const itemText = `Buu gui ${fmtNumber(summary.item_total)}`;
  const transitText = `Qua giang ${fmtNumber(summary.transit_bags)} tui`;
  const topItem = summary.top_item_type ? `Top buu gui: ${summary.top_item_type.label} (${fmtNumber(summary.top_item_type.value)})` : "Top buu gui: khong co";
  const topTransit = summary.top_transit_service ? `Top qua giang: ${summary.top_transit_service.label} (${fmtNumber(summary.top_transit_service.value)} tui)` : "Top qua giang: khong co";
  const support = summary.recommended_support ? `Ho tro uu tien ${summary.recommended_support.priority_shift} / Nghi ${summary.recommended_support.off}` : "Nhan su: xem theo ngay de co khuyen nghi chi tiet";
  qs("filterStatusMeta").textContent = `${itemText} / ${transitText} / ${topItem} / ${topTransit} / ${support}`;
}

function renderKpis() {
  const kpis = state.overview.kpis;
  const cards = [
    ["Tong san luong buu gui", fmtNumber(kpis.item_total)],
    ["Tong tui qua giang", fmtNumber(kpis.transit_bags)],
    ["Tong buu gui qua giang", fmtNumber(kpis.transit_items)],
    ["Tong kg qua giang", fmtNumber(kpis.transit_weight)],
    ["Dong trace phu hop", fmtNumber(kpis.item_trace_rows)],
    ["Item-ngay-ca khac nhau", fmtNumber(kpis.item_distinct_shift)],
  ];

  qs("kpiGrid").innerHTML = cards.map(([label, value]) => `
    <article class="kpi">
      <div class="kpi-label">${label}</div>
      <div class="kpi-value">${value}</div>
    </article>
  `).join("");
}

function renderTrendChart() {
  const rows = state.daily;
  const width = 860;
  const height = 280;
  const padding = { top: 20, right: 16, bottom: 34, left: 16 };
  const innerWidth = width - padding.left - padding.right;
  const innerHeight = height - padding.top - padding.bottom;
  const maxValue = Math.max(
    ...rows.map((row) => Math.max(row.item_total || 0, row.transit_bags_total || 0)),
    1,
  );

  const xPos = (index) => padding.left + (innerWidth * index) / (rows.length - 1);
  const yPos = (value) => padding.top + innerHeight - (innerHeight * value) / maxValue;

  const itemPoints = rows.map((row, index) => `${xPos(index)},${yPos(row.item_total)}`).join(" ");
  const transitPoints = rows.map((row, index) => `${xPos(index)},${yPos(row.transit_bags_total)}`).join(" ");
  const itemArea = `${padding.left},${padding.top + innerHeight} ${itemPoints} ${padding.left + innerWidth},${padding.top + innerHeight}`;
  const transitArea = `${padding.left},${padding.top + innerHeight} ${transitPoints} ${padding.left + innerWidth},${padding.top + innerHeight}`;

  const labels = rows
    .filter((row) => row.day === 1 || row.day % 5 === 0 || row.day === 31)
    .map((row) => {
      const index = rows.findIndex((x) => x.day === row.day);
      return `<text x="${xPos(index)}" y="${height - 8}" text-anchor="middle" fill="#68736a" font-size="11">${row.day}</text>`;
    })
    .join("");

  const grid = Array.from({ length: 4 }, (_, idx) => {
    const y = padding.top + (innerHeight * idx) / 3;
    return `<line x1="${padding.left}" y1="${y}" x2="${padding.left + innerWidth}" y2="${y}" stroke="rgba(33,47,39,0.08)" stroke-dasharray="4 6" />`;
  }).join("");

  qs("trendChart").innerHTML = `
    <svg class="chart-shell" viewBox="0 0 ${width} ${height}" preserveAspectRatio="none">
      <defs>
        <linearGradient id="itemFill" x1="0" x2="0" y1="0" y2="1">
          <stop offset="0%" stop-color="rgba(204,93,23,0.30)" />
          <stop offset="100%" stop-color="rgba(204,93,23,0.02)" />
        </linearGradient>
        <linearGradient id="transitFill" x1="0" x2="0" y1="0" y2="1">
          <stop offset="0%" stop-color="rgba(13,124,115,0.26)" />
          <stop offset="100%" stop-color="rgba(13,124,115,0.02)" />
        </linearGradient>
      </defs>
      ${grid}
      <polygon points="${itemArea}" fill="url(#itemFill)"></polygon>
      <polygon points="${transitArea}" fill="url(#transitFill)"></polygon>
      <polyline points="${itemPoints}" fill="none" stroke="#cc5d17" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"></polyline>
      <polyline points="${transitPoints}" fill="none" stroke="#0d7c73" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"></polyline>
      ${labels}
    </svg>
    <div class="chart-caption">
      <span>Buu gui va qua giang bien dong theo ngay trong thang 03/2026</span>
      <span>Dinh cao nhat: ${fmtNumber(maxValue)}</span>
    </div>
  `;
}

function renderDonuts() {
  const cards = state.overview.shift_cards;
  qs("shiftDonuts").innerHTML = cards.map((card) => {
    const itemColor = `conic-gradient(#cc5d17 0deg ${card.item_share * 3.6}deg, rgba(33,47,39,0.08) ${card.item_share * 3.6}deg 360deg)`;
    return `
      <article class="donut-card">
        <div class="donut" style="background:${itemColor}">
          <div class="donut-value">${card.item_share}%</div>
        </div>
        <div>
          <div class="shift-code">${card.label}</div>
          <div class="shift-volume">${fmtNumber(card.item_volume)}</div>
          <div class="muted">Buu gui trong thang</div>
          <div class="shift-card-line"><span>Tui qua giang</span><strong>${fmtNumber(card.transit_bags)}</strong></div>
          <div class="shift-card-line"><span>Ty trong qua giang</span><strong>${card.transit_bag_share}%</strong></div>
          <div class="shift-card-line"><span>Buu gui qua giang</span><strong>${fmtNumber(card.transit_items)}</strong></div>
        </div>
      </article>
    `;
  }).join("");
}

function renderShiftAdviceCards() {
  qs("shiftCards").innerHTML = state.overview.shift_cards.map((card) => `
    <article class="shift-card">
      <div class="shift-code">${card.code}</div>
      <div class="shift-volume">${fmtNumber(card.item_volume)}</div>
      <div class="muted">${card.label}</div>
      <div class="shift-card-line"><span>Uu tien nhan su</span><strong>${card.item_share >= 40 ? "Cao" : card.item_share >= 25 ? "Trung binh" : "Thap"}</strong></div>
      <div class="shift-card-line"><span>Tai buu gui</span><strong>${card.item_share}%</strong></div>
      <div class="shift-card-line"><span>Tai qua giang</span><strong>${card.transit_bag_share}%</strong></div>
    </article>
  `).join("");
}

function renderDailyBars() {
  const rows = state.daily;
  const maxItem = Math.max(...rows.map((r) => Math.max(r.CA1_item, r.CA2_item, r.CA3_item)), 1);
  const maxTransit = Math.max(...rows.map((r) => Math.max(r.CA1_transit_bags, r.CA2_transit_bags, r.CA3_transit_bags)), 1);

  qs("dailyBars").innerHTML = rows.map((row) => `
    <div class="daily-row">
      <div class="daily-label">${String(row.day).padStart(2, "0")}</div>
      <div class="stack">
        ${["CA1", "CA2", "CA3"].map((shift) => `
          <div class="stack-line">
            <div class="stack-tag">${shift}</div>
            <div class="bar-track"><div class="bar-fill items" style="width:${(row[`${shift}_item`] / maxItem) * 100}%"></div></div>
            <div class="bar-value">${fmtNumber(row[`${shift}_item`])}</div>
            <div class="bar-track"><div class="bar-fill transit" style="width:${(row[`${shift}_transit_bags`] / maxTransit) * 100}%"></div></div>
            <div class="bar-value">${fmtNumber(row[`${shift}_transit_bags`])}</div>
          </div>
        `).join("")}
      </div>
    </div>
  `).join("");
}

function renderMetricList(containerId, items, keyLabel, keyValue) {
  const maxValue = Math.max(...items.map((x) => Number(x[keyValue] || 0)), 1);
  qs(containerId).innerHTML = items.length ? items.map((row) => `
    <div class="metric-row">
      <div class="metric-head">
        <strong>${row[keyLabel]}</strong>
        <span>${fmtNumber(row[keyValue])}</span>
      </div>
      <div class="metric-bar">
        <div class="metric-bar-fill" style="width:${(Number(row[keyValue]) / maxValue) * 100}%"></div>
      </div>
    </div>
  `).join("") : `<div class="empty-state">Khong co du lieu cho bo loc hien tai.</div>`;
}

function renderPeaks() {
  qs("itemPeaks").innerHTML = state.overview.top_item_days.map((row) => `
    <div class="peak-row">
      <div class="peak-head">
        <strong>Ngay ${row.Ngay} / ${row.Ca}</strong>
        <span>${fmtNumber(row.SoLuong)}</span>
      </div>
    </div>
  `).join("");

  qs("transitPeaks").innerHTML = state.overview.top_transit_days.map((row) => `
    <div class="peak-row">
      <div class="peak-head">
        <strong>Ngay ${row.Ngay} / ${row.Ca}</strong>
        <span>${fmtNumber(row.SoTui)} tui</span>
      </div>
    </div>
  `).join("");
}

function renderRoutes() {
  qs("routesTable").innerHTML = state.routes.length ? state.routes.map((row) => `
    <tr>
      <td>${row.Tuyen}</td>
      <td>${row.ServiceCode}</td>
      <td>${fmtNumber(row.SoTui)}</td>
      <td>${fmtNumber(row.TongSoLuongBuuGui)}</td>
      <td>${fmtNumber(row.TongKhoiLuongKg)}</td>
    </tr>
  `).join("") : `<tr><td colspan="5" class="empty-state">Khong co du lieu tuyen cho bo loc hien tai.</td></tr>`;
}

function renderStaff() {
  const advice = state.staff.advice || [];
  const schedule = state.staff.schedule || [];

  qs("staffFocus").innerHTML = advice.slice(0, 4).map((row) => `
    <div class="focus-strip">
      <strong>${row.NoiDung}</strong>
      <div class="muted">${row.ChiTiet}</div>
    </div>
  `).join("");

  if (!schedule.length) {
    qs("staffSchedule").innerHTML = `<div class="empty-state">Chon ngay de xem lich nhan su.</div>`;
    return;
  }

  if (!state.day) {
    qs("staffSchedule").innerHTML = schedule.slice(0, 3).map((day) => `
      <div class="focus-strip">
        <strong>${day.Ngay} / ${day.Thu}</strong>
        <div class="muted">Ho tro uu tien: ${day.UuTienHoTro} / Nghi: ${day.Nghi}</div>
      </div>
    `).join("");
    return;
  }

  const day = schedule[0];
  qs("staffSchedule").innerHTML = `
    <div class="focus-strip">
      <strong>${day.Ngay} / ${day.Thu}</strong>
      <div class="muted">${day.GhiChu}</div>
    </div>
    <div class="schedule-grid">
      ${[
        ["CA1_1", day.CA1_1], ["CA1_2", day.CA1_2], ["CA1_3", day.CA1_3],
        ["CA2_1", day.CA2_1], ["CA2_2", day.CA2_2],
        ["CA3_1", day.CA3_1], ["CA3_2", day.CA3_2],
        ["Ho tro", day.HoTro], ["Nghi", day.Nghi],
      ].map(([label, value]) => `
        <div class="slot">
          <div class="slot-title">${label}</div>
          <div class="slot-person">${value}</div>
        </div>
      `).join("")}
    </div>
  `;
}

function renderFiles() {
  qs("fileInventory").innerHTML = state.files.map((file) => `
    <div class="file-card">
      <div class="file-head">
        <strong>${file.kind}</strong>
        <span>${file.source}</span>
      </div>
      <div class="muted">${file.filename}</div>
      <div class="muted">${fmtNumber(file.size)} bytes</div>
    </div>
  `).join("");
}

function renderModuleVisibility() {
  document.querySelectorAll(".module-panel").forEach((panel) => {
    panel.classList.toggle("hidden", panel.dataset.module !== state.activeModule);
  });
  document.querySelectorAll(".module-tab").forEach((tab) => {
    tab.classList.toggle("active", tab.dataset.module === state.activeModule);
  });
}

function populateFilters() {
  const dayFilter = qs("dayFilter");
  const shiftFilter = qs("shiftFilter");

  dayFilter.innerHTML = `<option value="">Toan thang</option>` +
    state.filters.days.map((day) => `<option value="${day}">Ngay ${day}</option>`).join("");
  shiftFilter.innerHTML = `<option value="">Tat ca ca</option>` +
    state.filters.shifts.map((shift) => `<option value="${shift.code}">${shift.label}</option>`).join("");

  dayFilter.value = state.day;
  shiftFilter.value = state.shift;

  dayFilter.onchange = async (event) => {
    state.day = event.target.value;
    await refreshDetail();
  };
  shiftFilter.onchange = async (event) => {
    state.shift = event.target.value;
    await refreshDetail();
  };
}

async function refreshFiles() {
  state.files = await requestJson("/api/files");
  renderFiles();
}

async function refreshDetail() {
  const query = buildQuery();
  const staffQuery = state.day ? `?day=${state.day}` : "";
  [state.summary, state.mix, state.routes, state.staff] = await Promise.all([
    requestJson(`/api/summary${query}`),
    requestJson(`/api/mix${query}`),
    requestJson(`/api/routes${query}`),
    requestJson(`/api/staff${staffQuery}`),
  ]);

  renderFilterStatus();
  renderMetricList("itemMix", state.mix.item_mix, "Loai", "SoLuong");
  renderMetricList("transitMix", state.mix.transit_mix, "ServiceCode", "SoTui");
  renderRoutes();
  renderStaff();
}

async function refreshDashboard() {
  [state.filters, state.overview, state.daily] = await Promise.all([
    requestJson("/api/filters"),
    requestJson("/api/overview"),
    requestJson("/api/daily"),
  ]);
  renderKpis();
  renderTrendChart();
  renderDonuts();
  renderShiftAdviceCards();
  renderDailyBars();
  renderPeaks();
  populateFilters();
  await refreshDetail();
}

function bindAuth() {
  qs("loginForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    const username = qs("loginUser").value.trim();
    const password = qs("loginPassword").value;
    try {
      const result = await requestJson("/api/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, password }),
      });
      state.auth = result;
      hideLogin();
      await initAuthenticated();
    } catch (error) {
      qs("loginMessage").textContent = error.message;
    }
  });

  qs("logoutBtn").addEventListener("click", async () => {
    await requestJson("/api/logout", { method: "POST" });
    state.auth = null;
    qs("sessionBadge").textContent = "Chua dang nhap";
    showLogin("Hay dang nhap lai de tiep tuc.");
  });
}

function bindUploadForms() {
  document.querySelectorAll(".upload-form").forEach((form) => {
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      const kind = form.dataset.kind;
      const input = form.querySelector("input[type='file']");
      if (!input.files.length) {
        qs("uploadMessage").textContent = "Hay chon file .xlsx truoc khi upload.";
        return;
      }
      const body = new FormData();
      body.append("file_kind", kind);
      body.append("excel_file", input.files[0]);
      try {
        qs("uploadMessage").textContent = "Dang upload...";
        await requestJson("/api/upload", { method: "POST", body });
        input.value = "";
        qs("uploadMessage").textContent = `Da cap nhat file ${kind}. Dashboard dang tai lai du lieu.`;
        await refreshFiles();
        await refreshDashboard();
      } catch (error) {
        qs("uploadMessage").textContent = error.message;
      }
    });
  });

  document.querySelectorAll(".reset-btn").forEach((button) => {
    button.addEventListener("click", async () => {
      const body = new FormData();
      body.append("file_kind", button.dataset.kind);
      try {
        qs("uploadMessage").textContent = "Dang reset file upload...";
        await requestJson("/api/reset-file", { method: "POST", body });
        qs("uploadMessage").textContent = `Da reset file ${button.dataset.kind}, app quay ve file tren Desktop.`;
        await refreshFiles();
        await refreshDashboard();
      } catch (error) {
        qs("uploadMessage").textContent = error.message;
      }
    });
  });
}

function bindModules() {
  document.querySelectorAll(".module-tab").forEach((button) => {
    button.addEventListener("click", () => {
      state.activeModule = button.dataset.module;
      renderModuleVisibility();
    });
  });
}

async function initAuthenticated() {
  const session = await requestJson("/api/session");
  state.auth = session;
  qs("sessionBadge").textContent = `Dang dang nhap: ${session.username}`;
  state.files = session.files || [];
  hideLogin();
  renderFiles();
  renderModuleVisibility();
  await refreshDashboard();
}

async function boot() {
  bindAuth();
  bindUploadForms();
  bindModules();
  try {
    await initAuthenticated();
  } catch (_error) {
    showLogin("Dang nhap de vao dashboard.");
  }
}

boot().catch((error) => {
  document.body.innerHTML = `<pre style="padding:24px;color:#7a1b0f;font-family:var(--app-font-family)">${error.stack}</pre>`;
});
