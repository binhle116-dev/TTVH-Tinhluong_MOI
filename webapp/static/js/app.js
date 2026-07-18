import { api } from "./api.js?v=20260717_attendance_only_rules";
import { safeLocalStorageGet, safeLocalStorageSet } from "./storage.js?v=20260717_attendance_only_rules";
import { buildQuery, fmtDateTime, fmtNumber, qs } from "./utils.js?v=20260717_attendance_only_rules";

const PROCESS_MODULES = ["production", "transit", "transport", "collection", "delivery"];
const MODULE_CAPABILITIES = ["production", "transit", "transport", "collection", "delivery"];
const UI_PREF_KEY = "vnpost-shift-dashboard-ui";

const PROCESS_LABELS = {
  production: "Khai thác",
  transit: "Quá giang",
  transport: "Vận chuyển",
  collection: "Thu gom",
  delivery: "Phát",
  labor: "Lao động",
};

const state = {
  auth: null,
  office: "530100",
  month: "",
  day: "",
  shift: "",
  selectedDownloadKind: "",
  selectedDownloadMonth: "",
  activeModule: "overview",
  filters: null,
  overview: null,
  daily: [],
  summary: null,
  mix: null,
  routes: [],
  monthlyComparison: [],
  today: null,
  transport: null,
  collection: null,
  delivery: null,
  labor: null,
  attendance530100: { rows: [], warnings: [] },
  attendance530100Status: null,
  attendance530100History: [],
  attendance530100Labor: { rows: [], count: 0 },
  attendance530100DraftRows: [],
  attendance530100Preview: null,
  attendance530100PreviewError: "",
  attendance530100Comparison: null,
  attendance530100ComparisonError: "",
  attendance530100UiError: "",
  attendance530100Year: String(new Date().getFullYear()),
  attendance530100Month: String(new Date().getMonth() + 1),
  attendance530100AllocationMethod: "A1_COEFFICIENT_WEIGHTED",
  wages: null,
  downloads: [],
  systemInfo: null,
  dataStatus: { rows: [] },
  operationsHealth: null,
  userAdmin: null,
  selectedManagedUser: "",
  selectedPayrollEmployee: "",
};

function loadUiPrefs() {
  try {
    return JSON.parse(safeLocalStorageGet(UI_PREF_KEY, "{}") || "{}");
  } catch {
    return {};
  }
}

function saveUiPrefs() {
  try {
    const current = loadUiPrefs();
    const username = state.auth?.username || "guest";
    current[username] = {
      office: state.office,
      month: state.month,
      day: state.day,
      shift: state.shift,
      activeModule: state.activeModule,
      selectedDownloadKind: state.selectedDownloadKind,
      selectedDownloadMonth: state.selectedDownloadMonth,
      selectedPayrollEmployee: state.selectedPayrollEmployee,
    };
    safeLocalStorageSet(UI_PREF_KEY, JSON.stringify(current));
  } catch {
    // Ignore localStorage errors in restricted browsers.
  }
}

function restoreUiPrefs(session) {
  const allPrefs = loadUiPrefs();
  const prefs = allPrefs[session?.username || "guest"] || {};
  const allowedOffices = new Set((session?.offices || []).map((item) => item.code));
  state.office = allowedOffices.has(prefs.office) ? prefs.office : (session.default_office || session.offices?.[0]?.code || "530100");
  state.month = prefs.month || "";
  state.day = prefs.day || "";
  state.shift = prefs.shift || "";
  state.selectedDownloadKind = prefs.selectedDownloadKind || "";
  state.selectedDownloadMonth = prefs.selectedDownloadMonth || "";
  state.selectedPayrollEmployee = prefs.selectedPayrollEmployee || "";
  state.activeModule = prefs.activeModule || "overview";
  if (state.activeModule === "admin" && !session?.is_admin) {
    state.activeModule = "overview";
  }
}

const MODULE_META = {
  overview: {
    title: "Dashboard Tổng quan",
    subtitle: "Theo dõi toàn cảnh sản lượng và trạng thái dữ liệu theo bưu cục.",
  },
  production: {
    title: "Khai thác",
    subtitle: "Phân tích sản lượng khai thác theo ngày, ca và cơ cấu dịch vụ.",
  },
  transit: {
    title: "Quá giang",
    subtitle: "Theo dõi túi quá giang, tuyến quá giang và cơ cấu dịch vụ.",
  },
  transport: {
    title: "Vận chuyển VCC2",
    subtitle: "Thống kê km, kg và tiền vận chuyển theo đơn vị, đường thư, lái xe.",
  },
  collection: {
    title: "Thu gom",
    subtitle: "Theo dõi sản lượng thu gom theo tháng, hợp đồng và phương tiện.",
  },
  delivery: {
    title: "Phát",
    subtitle: "Công đoạn này đang chờ bổ sung nguồn dữ liệu.",
  },
  labor: {
    title: "Lao động",
    subtitle: "Danh mục lao động trực thuộc từng bưu cục vận hành.",
  },
  attendance: {
    title: "Chấm công KTC1 - 530100",
    subtitle: "Biểu chấm công riêng cho Bưu cục KTC1 Huế 1 với 3 ca cố định.",
  },
  today: {
    title: "Hôm nay",
    subtitle: "Sản lượng ngày khai thác hiện tại theo ca vận hành.",
  },
  wages: {
    title: "Tiền lương",
    subtitle: "Theo dõi lương công đoạn, biến động lương và phiếu lương từng lao động.",
  },
  downloads: {
    title: "Xuất báo cáo",
    subtitle: "Tải một file tổng hợp theo bưu cục và tháng.",
  },
  data: {
    title: "Trạng thái dữ liệu",
    subtitle: "Kiểm tra nguồn SQL, Excel và phạm vi dữ liệu hiện có.",
  },
  admin: {
    title: "Quản trị người dùng",
    subtitle: "Quản lý tài khoản, phân quyền bưu cục và user nội bộ.",
  },
};

function showLogin(message = "") {
  qs("loginOverlay").classList.add("active");
  qs("loginMessage").textContent = message;
}

function hideLogin() {
  qs("loginOverlay").classList.remove("active");
  qs("loginMessage").textContent = "";
}

function fmtMoney(value) {
  return `${fmtNumber(value || 0)} đ`;
}

function fmtPct(value) {
  const num = Number(value || 0);
  const normalized = Number.isInteger(num) ? num.toString() : num.toFixed(1);
  return `${num >= 0 ? "+" : ""}${normalized}%`;
}

function fmtPhoneNumber(value) {
  const digits = String(value || "").replace(/\D/g, "");
  if (!digits) return "-";
  if (digits.length === 9) return `0${digits}`;
  if (digits.length > 10) return digits.slice(-10);
  return digits;
}

function fmtHrmCode(value, fallback = "-") {
  const text = String(value ?? "").trim();
  if (!text || ["null", "none", "nan"].includes(text.toLowerCase())) return fallback;
  const digits = text.replace(/\D/g, "");
  if (digits) return digits.slice(-8).padStart(8, "0");
  return text.toUpperCase();
}

function fmtEmployeeCode(value, isUnallocated = false) {
  return fmtHrmCode(value, isUnallocated ? "TỔNG HỢP" : "-");
}

function setLoading(active, message = "Đang tải dữ liệu...") {
  const overlay = qs("loadingOverlay");
  const copy = qs("loadingMessage");
  if (copy) {
    copy.textContent = message;
  }
  if (overlay) {
    overlay.classList.toggle("active", Boolean(active));
  }
}

function showToast(message, kind = "error", timeout = 4500) {
  const stack = qs("toastStack");
  if (!stack || !message) return;
  const item = document.createElement("div");
  item.className = `toast ${kind}`;
  item.textContent = message;
  stack.appendChild(item);
  window.setTimeout(() => {
    item.remove();
  }, timeout);
}

function currentOfficeMeta() {
  return state.filters?.offices?.find((item) => item.code === state.office)
    || state.auth?.offices?.find((item) => item.code === state.office)
    || null;
}

function currentOfficeName() {
  return currentOfficeMeta()?.name || state.summary?.office_name || "Bưu điện TP Huế";
}

function currentOfficeProcesses() {
  return currentOfficeMeta()?.processes || state.filters?.processes || {};
}

function currentOfficeProcessStatus() {
  return currentOfficeMeta()?.process_status || state.filters?.process_status || {};
}

function currentOfficeProcessMessages() {
  return currentOfficeMeta()?.process_messages || state.filters?.process_messages || {};
}

function canAccessAttendance530100() {
  return Boolean((state.auth?.offices || []).some((office) => office.code === "530100"));
}

function isAttendance530100Admin() {
  return Boolean(state.auth?.is_admin);
}

function currentAttendance530100MonthKey() {
  return `${state.attendance530100Year}-${String(state.attendance530100Month).padStart(2, "0")}`;
}

function clearAttendance530100Preview() {
  state.attendance530100Preview = null;
  state.attendance530100PreviewError = "";
  state.attendance530100Comparison = null;
  state.attendance530100ComparisonError = "";
}

function allocationMethodLabel(method) {
  if (method === "A2_SHIFT_COUNT") return "A2 - Theo số ca";
  return "A1 - Theo tổng hệ số chấm công";
}

function processLabel(module) {
  return PROCESS_LABELS[module] || module;
}

function moduleUsesSql(module = state.activeModule) {
  return ["overview", "production", "transit", "today", "wages"].includes(module);
}

function moduleUsesDayShift(module = state.activeModule) {
  return ["overview", "production", "transit", "today"].includes(module);
}

function officeSupportsModule(module = state.activeModule) {
  if (["overview", "downloads", "data", "admin", "labor"].includes(module)) {
    return true;
  }
  return Boolean(currentOfficeProcesses()?.[module]);
}

function canOpenModuleWithoutCapability(module) {
  return ["transport", "collection", "delivery"].includes(module);
}

function unavailableMessage(module = state.activeModule) {
  const officeName = currentOfficeName();
  if (module === "collection") {
    return `${officeName} chưa có file Thu gom cho công đoạn này.`;
  }
  if (module === "transport") {
    return `${officeName} chưa có file VCC2 cho công đoạn này.`;
  }
  if (module === "delivery") {
    return `${officeName} chưa được bổ sung nguồn dữ liệu công đoạn phát.`;
  }
  return `${officeName} chưa có Database cho công đoạn này.`;
}

function emptyOverviewPayload() {
  return {
    office_name: currentOfficeName(),
    kpis: {
      item_total: 0,
      transit_bags: 0,
      transit_items: 0,
      transit_weight: 0,
      latest_item_relevant: "",
      latest_transit_relevant: "",
    },
    shift_cards: [],
    top_item_days: [],
    top_transit_days: [],
  };
}

function emptySummaryPayload() {
  return {
    scope_label: unavailableMessage(),
    item_total: 0,
    transit_bags: 0,
    transit_items: 0,
    transit_weight: 0,
    top_item_type: null,
    top_transit_service: null,
  };
}

function emptyMixPayload() {
  return {
    item_mix: [],
    transit_mix: [],
  };
}

function emptyTransportPayload() {
  return {
    scope_label: state.month ? `Tháng ${String(state.month).padStart(2, "0")}/2026` : "Tất cả tháng",
    summary: {},
    monthly_comparison: [],
    by_unit: [],
    by_route: [],
    by_driver: [],
    warning: unavailableMessage("transport"),
  };
}

function emptyCollectionPayload() {
  return {
    scope_label: state.month ? `Tháng ${String(state.month).padStart(2, "0")}/2026` : "Tất cả tháng",
    summary: {},
    monthly_comparison: [],
    by_contract: [],
    by_vehicle: [],
    details: [],
    employee_wages: [],
    other_offices: [],
    warning: unavailableMessage("collection"),
  };
}

function emptyDeliveryPayload() {
  return {
    scope_label: state.month ? `Tháng ${String(state.month).padStart(2, "0")}/2026` : "Tất cả tháng",
    summary: {},
    monthly_comparison: [],
    by_service: [],
    by_route: [],
    by_employee: [],
    details: [],
    warning: unavailableMessage("delivery"),
  };
}

function emptyTodayPayload() {
  return {
    office_name: currentOfficeName(),
    date_label: "",
    item_total: 0,
    transit_bags: 0,
    transit_items: 0,
    latest_item_relevant: "",
    latest_item_any: "",
    latest_transit_relevant: "",
    latest_transit_any: "",
    shifts: [],
    warning: unavailableMessage("today"),
  };
}

function statusCard(label, value, note, scope = false) {
  return `<article class="kpi ${scope ? "scope" : ""}"><div class="kpi-label">${label}</div><div class="kpi-value">${value}</div><div class="kpi-note">${note}</div></article>`;
}

function trendBadge(value, label) {
  const num = Number(value || 0);
  const direction = num > 0 ? "up" : (num < 0 ? "down" : "neutral");
  return `<span class="trend-badge ${direction}">${label} ${fmtPct(num)}</span>`;
}

function progressBar(value, kind = "") {
  const width = Math.max(0, Math.min(100, Number(value || 0)));
  return `<div class="mini-progress"><div class="mini-progress-fill ${kind}" style="width:${width}%"></div></div>`;
}

function formatDiagnostics(payload) {
  const diagnostics = payload?.diagnostics || {};
  const parts = [];
  if (diagnostics.source) parts.push(`Nguồn: ${diagnostics.source}`);
  if (typeof diagnostics.source_file_count === "number") parts.push(`File nguồn: ${fmtNumber(diagnostics.source_file_count)}`);
  if (typeof diagnostics.total_rows_before_office === "number") parts.push(`Dòng trước lọc office: ${fmtNumber(diagnostics.total_rows_before_office)}`);
  if (Array.isArray(diagnostics.office_aliases) && diagnostics.office_aliases.length) parts.push(`Alias office: ${diagnostics.office_aliases.join(", ")}`);
  return parts.join(" • ");
}

function buildEmptyWarningCard(payload, emptyLabel = "Không có dữ liệu") {
  if (!(payload?.warning) && !(payload?.diagnostics?.message)) return "";
  const detail = payload?.diagnostics?.message || payload?.warning || "";
  const meta = formatDiagnostics(payload);
  return statusCard("Cảnh báo dữ liệu", emptyLabel, meta ? `${detail} • ${meta}` : detail, true);
}

function renderPageHeader() {
  const meta = MODULE_META[state.activeModule] || MODULE_META.overview;
  const officeName = currentOfficeName();
  qs("pageTitle").textContent = meta.title;
  qs("pageOfficeChip").textContent = officeName.toUpperCase();
  document.title = `${meta.title} | Dashboard sản lượng theo ca`;
}

function renderOfficeCapabilities() {
  const container = qs("officeCapabilityChips");
  const officeMeta = currentOfficeMeta();
  const processes = officeMeta?.processes || {};
  const processStatus = officeMeta?.process_status || state.filters?.process_status || {};
  const processMessages = officeMeta?.process_messages || state.filters?.process_messages || {};
  if (!container) return;

  container.innerHTML = MODULE_CAPABILITIES.map((module) => {
    const available = Boolean(processes[module]);
    const status = processStatus[module] || (available ? "available" : "unsupported");
    const css = status === "available" ? "available" : "unavailable";
    const text = status === "available" ? "Sẵn dữ liệu" : (status === "empty" ? "Chưa có dữ liệu" : "Chưa có nguồn");
    const message = processMessages[module] || "";
    return `<span class="capability-chip ${css}" title="${message}">${processLabel(module)} - ${text}</span>`;
  }).join("");
}

function renderNavAvailability() {
  const processes = currentOfficeProcesses();

  document.querySelectorAll(".process-tab, .process-subtab").forEach((button) => {
    const module = button.dataset.module;
    const disabled = (module === "production" || module === "transit")
      ? !processes.production
      : (!processes[module] && !canOpenModuleWithoutCapability(module));
    button.classList.toggle("is-disabled", Boolean(disabled));
    button.disabled = Boolean(disabled);
    button.title = disabled ? unavailableMessage(module) : "";
  });
}

function renderOfficeTree() {}

function renderModuleVisibility() {
  const adminTab = qs("adminTab");
  const attendanceTab = qs("attendance530100Tab");
  if (adminTab) {
    adminTab.classList.toggle("hidden", !state.auth?.is_admin);
    if (!state.auth?.is_admin && state.activeModule === "admin") {
      state.activeModule = "overview";
    }
  }
  if (attendanceTab) {
    attendanceTab.classList.toggle("hidden", !canAccessAttendance530100());
    if (!canAccessAttendance530100() && state.activeModule === "attendance") {
      state.activeModule = "overview";
    }
  }

  document.querySelectorAll(".module-panel").forEach((panel) => {
    panel.classList.toggle("hidden", panel.dataset.module !== state.activeModule);
  });

  document.querySelectorAll(".module-tab").forEach((tab) => {
    tab.classList.toggle("active", tab.dataset.module === state.activeModule);
  });

  document.querySelectorAll(".process-tab").forEach((tab) => {
    const isActive = (tab.dataset.module === "production" && ["production", "transit"].includes(state.activeModule))
      || tab.dataset.module === state.activeModule;
    tab.classList.toggle("active", isActive);
  });

  document.querySelectorAll(".process-subtab").forEach((tab) => {
    tab.classList.toggle("active", tab.dataset.module === state.activeModule);
  });

  renderPageHeader();
}

function renderFilterStatus() {
  const monthCount = (state.filters?.months || []).length;
  const meta = MODULE_META[state.activeModule] || MODULE_META.overview;
  qs("pageOfficeChip").textContent = currentOfficeName().toUpperCase();

  if (state.activeModule === "collection") {
    const summary = state.collection?.summary || {};
    qs("filterStatus").textContent = `Thu gom / ${state.collection?.scope_label || "Chưa chọn tháng"}`;
    qs("filterStatusMeta").textContent = state.collection?.warning
      || `Tổng ${fmtNumber(summary.total_items || 0)} • <=2kg ${fmtNumber(summary.total_under_2kg || 0)} • >2kg ${fmtNumber(summary.total_over_2kg || 0)}`;
    return;
  }

  if (state.activeModule === "transport") {
    const summary = state.transport?.summary || {};
    qs("filterStatus").textContent = `Vận chuyển / ${state.transport?.scope_label || "Chưa chọn tháng"}`;
    qs("filterStatusMeta").textContent = state.transport?.warning
      || `Km ${fmtNumber(summary.total_km || 0)} • Kg ${fmtNumber(summary.total_weight_kg || 0)} • Tổng tiền ${fmtMoney(summary.grand_total || 0)}`;
    return;
  }

  if (state.activeModule === "delivery") {
    const summary = state.delivery?.summary || {};
    qs("filterStatus").textContent = `Phát / ${state.delivery?.scope_label || "Chưa chọn tháng"}`;
    qs("filterStatusMeta").textContent = state.delivery?.warning
      || `Sản lượng ${fmtNumber(summary.item_total || 0)} • Lao động ${fmtNumber(summary.employee_count || 0)} • Tiền lương ${fmtMoney(summary.total_wage || 0)}`;
    return;
  }

  if (state.activeModule === "labor") {
    const summary = state.labor || {};
    qs("filterStatus").textContent = `Lao động / ${summary.office_name || currentOfficeName()}`;
    qs("filterStatusMeta").textContent = summary.error
      || `Tổng ${fmtNumber(summary.count || 0)} lao động trực thuộc bưu cục đang chọn.`;
    return;
  }

  if (state.activeModule === "attendance") {
    const payload = state.attendance530100 || { rows: [] };
    const status = state.attendance530100Status?.status || payload.status || "DRAFT";
    qs("pageOfficeChip").textContent = "KTC1 HUẾ 1";
    qs("filterStatus").textContent = `Chấm công / Tháng ${String(state.attendance530100Month || "").padStart(2, "0")}/${state.attendance530100Year || ""}`;
    qs("filterStatusMeta").textContent = !canAccessAttendance530100()
      ? "Tài khoản hiện tại không có quyền dùng biểu chấm công 530100."
      : `Trạng thái ${status} • Đang có ${fmtNumber(payload.rows?.length || 0)} dòng chấm công nháp/lưu cho kỳ đang chọn.`;
    return;
  }

  if (state.activeModule === "wages") {
    const summary = state.wages?.payroll_v2?.summary || {};
    qs("filterStatus").textContent = `Tiền lương / ${state.wages?.scope_label || "Chưa chọn tháng"}`;
    qs("filterStatusMeta").textContent = `Tổng lương ${fmtMoney(summary.grand_total_wage || 0)} • Lao động phát sinh ${fmtNumber(summary.active_payroll_labor || 0)} • Chưa phân bổ ${fmtMoney(summary.unallocated_total_wage || 0)}`;
    return;
  }

  if (state.activeModule === "downloads") {
    qs("filterStatus").textContent = `Tải file / ${currentOfficeName()}`;
    qs("filterStatusMeta").textContent = "Chọn bưu cục và tháng để tải một file tổng hợp toàn bộ công đoạn.";
    return;
  }

  if (!officeSupportsModule()) {
    qs("filterStatus").textContent = `Chưa có dữ liệu ${processLabel(state.activeModule)}`;
    qs("filterStatusMeta").textContent = unavailableMessage();
    return;
  }

  if (!state.summary) {
    qs("filterStatus").textContent = "Chưa tải dữ liệu";
    qs("filterStatusMeta").textContent = monthCount ? `Dữ liệu: ${monthCount} tháng hiện có` : meta.subtitle;
    return;
  }

  qs("filterStatus").textContent = state.summary.scope_label || meta.title;
  qs("filterStatusMeta").textContent = monthCount
    ? `Dữ liệu: ${monthCount} tháng • Sản lượng ${fmtNumber(state.summary.item_total || 0)} • Quá giang ${fmtNumber(state.summary.transit_bags || 0)} túi`
    : meta.subtitle;
}

function renderFilters() {
  qs("officeFilter").innerHTML = (state.filters?.offices || [])
    .map((office) => `<option value="${office.code}">${office.name}</option>`)
    .join("");

  qs("monthFilter").innerHTML = `<option value="">Tất cả tháng</option>${(state.filters?.months || [])
    .map((month) => `<option value="${month}">Tháng ${String(month).padStart(2, "0")}/2026</option>`)
    .join("")}`;

  const days = state.filters?.days_by_month?.[String(state.month)] || [];
  const dayShiftEnabled = moduleUsesDayShift() && officeSupportsModule() && Boolean(currentOfficeMeta()?.sql_code);

  qs("dayFilter").innerHTML = dayShiftEnabled
    ? `<option value="">Toàn tháng</option>${days.map((day) => `<option value="${day}">Ngày ${day}</option>`).join("")}`
    : `<option value="">Không áp dụng</option>`;

  qs("shiftFilter").innerHTML = dayShiftEnabled
    ? `<option value="">Tất cả ca</option>${(state.filters?.shifts || []).map((shift) => `<option value="${shift.code}">${shift.label}</option>`).join("")}`
    : `<option value="">Không áp dụng</option>`;

  qs("officeFilter").value = state.office;
  qs("monthFilter").value = state.month;
  qs("dayFilter").value = state.day;
  qs("shiftFilter").value = state.shift;

  qs("monthFilter").disabled = !(state.filters?.months || []).length;
  qs("dayFilter").disabled = !dayShiftEnabled;
  qs("shiftFilter").disabled = !dayShiftEnabled;
}

function renderOverviewLegacy() {
  const supported = officeSupportsModule("overview");
  const payload = supported ? (state.overview || emptyOverviewPayload()) : emptyOverviewPayload();
  const kpis = payload.kpis || {};

  qs("kpiGrid").innerHTML = [
    statusCard("Bưu cục vận hành", payload.office_name || currentOfficeName(), supported ? `Trace khai thác: ${fmtDateTime(kpis.latest_item_relevant)}` : unavailableMessage("overview"), true),
    statusCard("Sản lượng khai thác", fmtNumber(kpis.item_total || 0), supported ? "Tổng bưu gửi theo phạm vi lọc đang xem." : "Chờ Database khai thác."),
    statusCard("Túi quá giang", fmtNumber(kpis.transit_bags || 0), supported ? `Bưu gửi trong túi: ${fmtNumber(kpis.transit_items || 0)}` : "Chờ Database quá giang."),
    statusCard("Khối lượng quá giang", `${fmtNumber(kpis.transit_weight || 0)} kg`, supported ? `Trace quá giang: ${fmtDateTime(kpis.latest_transit_relevant)}` : "Chưa có dữ liệu."),
    statusCard("Mật độ vận hành", supported ? `${fmtNumber((kpis.item_total || 0) + (kpis.transit_items || 0))}` : "-", supported ? "Gộp khai thác và bưu gửi quá giang trong kỳ." : "Chưa có dữ liệu."),
    statusCard("Cập nhật hệ thống", fmtDateTime(kpis.latest_item_relevant), supported ? `Mốc gần nhất của quá giang: ${fmtDateTime(kpis.latest_transit_relevant)}` : "Chưa có mốc cập nhật từ SQL."),
  ].join("");

  qs("monthlyCompare").innerHTML = supported
    ? (state.monthlyComparison || []).map((row) => `
        <article class="kpi ${String(row.Thang) === String(state.month) ? "scope" : ""}">
          <div class="kpi-label">Tháng ${String(row.Thang).padStart(2, "0")}/2026</div>
          <div class="kpi-value">${fmtNumber(row.item_total)}</div>
          <div class="kpi-note">Quá giang ${fmtNumber(row.transit_bags)} túi • Theo dõi nhịp tăng/giảm giữa các tháng.</div>
          <div class="kpi-meta">
            ${trendBadge(row.item_change_pct || 0, "Sản lượng")}
            ${trendBadge(row.transit_change_pct || 0, "Quá giang")}
          </div>
        </article>
      `).join("") || `<div class="empty-state">Chưa có dữ liệu so sánh tháng.</div>`
    : `<div class="empty-state">${unavailableMessage("overview")}</div>`;

  qs("shiftCards").innerHTML = supported
    ? (payload.shift_cards || []).map((card) => `
        <article class="shift-card">
          <div class="shift-code">${card.label}</div>
          <div class="shift-volume">${fmtNumber(card.item_volume)}</div>
          <div class="muted">Tỷ trọng bưu gửi ${card.item_share}%</div>
          ${progressBar(card.item_share || 0)}
          <div class="shift-card-line"><span>Túi quá giang</span><strong>${fmtNumber(card.transit_bags)}</strong></div>
          <div class="shift-card-line"><span>Tỷ trọng quá giang</span><strong>${card.transit_bag_share}%</strong></div>
          ${progressBar(card.transit_bag_share || 0, "transit")}
          <div class="shift-card-line"><span>Bưu gửi quá giang</span><strong>${fmtNumber(card.transit_items)}</strong></div>
        </article>
      `).join("") || `<div class="empty-state">Chưa có dữ liệu theo ca.</div>`
    : `<div class="empty-state">${unavailableMessage("overview")}</div>`;

  qs("itemPeaks").innerHTML = supported
    ? (payload.top_item_days || []).map((row, index) => `
        <div class="peak-row">
          <div class="peak-head">
            <div class="peak-title"><span class="rank-badge">#${index + 1}</span><strong>Ngày ${row.Ngay} / ${row.Ca}</strong></div>
            <span>${fmtNumber(row.SoLuong)}</span>
          </div>
          <div class="metric-foot">Mốc cao điểm khai thác được ghi nhận trong kỳ đang xem.</div>
        </div>
      `).join("") || `<div class="empty-state">Không có dữ liệu.</div>`
    : `<div class="empty-state">${unavailableMessage("overview")}</div>`;

  qs("transitPeaks").innerHTML = supported
    ? (payload.top_transit_days || []).map((row, index) => `
        <div class="peak-row">
          <div class="peak-head">
            <div class="peak-title"><span class="rank-badge">#${index + 1}</span><strong>Ngày ${row.Ngay} / ${row.Ca}</strong></div>
            <span>${fmtNumber(row.SoTui)} túi</span>
          </div>
          <div class="metric-foot">Ngày quá giang cao giúp nhận diện sớm khung tải vận hành.</div>
        </div>
      `).join("") || `<div class="empty-state">Không có dữ liệu.</div>`
    : `<div class="empty-state">${unavailableMessage("overview")}</div>`;
}

function renderProduction() {
  if (!officeSupportsModule("production")) {
    qs("productionStatus").innerHTML = statusCard("Trạng thái", "Chờ Database", unavailableMessage("production"), true);
    qs("dailyBars").innerHTML = `<div class="empty-state">${unavailableMessage("production")}</div>`;
    qs("itemMix").innerHTML = `<div class="empty-state">${unavailableMessage("production")}</div>`;
    return;
  }

  const summary = state.summary || emptySummaryPayload();
  const mix = state.mix?.item_mix || [];

  qs("productionStatus").innerHTML = [
    statusCard("Phạm vi đang xem", summary.scope_label || "-", "Áp dụng cho toàn bộ số liệu khai thác.", true),
    statusCard("Tổng sản lượng", fmtNumber(summary.item_total || 0), "Tổng bưu gửi theo bộ lọc hiện tại."),
    statusCard("Loại nổi bật", summary.top_item_type ? `${summary.top_item_type.label} (${fmtNumber(summary.top_item_type.value)})` : "Không có", `Số loại đang hiển thị: ${fmtNumber(mix.length)}`),
    statusCard("Trạng thái lọc", state.day ? "Đã lọc theo ngày" : "Đang xem toàn tháng", state.shift ? `Đang xem riêng ${state.shift}.` : "Đang gộp cả 3 ca."),
  ].join("");

  const rows = state.day ? state.daily.filter((row) => String(row.day) === String(state.day)) : state.daily;
  const shifts = state.shift ? [state.shift] : ["CA1", "CA2", "CA3"];
  const maxItem = Math.max(...rows.map((row) => Math.max(...shifts.map((shift) => row[`${shift}_item`] || 0))), 1);
  const maxTransit = Math.max(...rows.map((row) => Math.max(...shifts.map((shift) => row[`${shift}_transit_bags`] || 0))), 1);

  qs("dailyBars").innerHTML = rows.map((row) => `
    <div class="daily-row">
      <div class="daily-label">${String(row.day).padStart(2, "0")}</div>
      <div class="stack">
        ${shifts.map((shift) => `
          <div class="stack-line">
            <div class="stack-tag">${shift}</div>
            <div class="bar-track"><div class="bar-fill items" style="width:${((row[`${shift}_item`] || 0) / maxItem) * 100}%"></div></div>
            <div class="bar-value">${fmtNumber(row[`${shift}_item`] || 0)}</div>
            <div class="bar-track"><div class="bar-fill transit" style="width:${((row[`${shift}_transit_bags`] || 0) / maxTransit) * 100}%"></div></div>
            <div class="bar-value">${fmtNumber(row[`${shift}_transit_bags`] || 0)}</div>
          </div>
        `).join("")}
      </div>
    </div>
  `).join("") || `<div class="empty-state">Không có dữ liệu theo ngày cho bộ lọc hiện tại.</div>`;

  const maxMix = Math.max(...mix.map((row) => Number(row.SoLuong || 0)), 1);
  qs("itemMix").innerHTML = mix.map((row) => `
    <div class="metric-row">
      <div class="metric-head"><strong>${row.Loai}</strong><span>${fmtNumber(row.SoLuong)}</span></div>
      <div class="metric-bar"><div class="metric-bar-fill" style="width:${(Number(row.SoLuong || 0) / maxMix) * 100}%"></div></div>
    </div>
  `).join("") || `<div class="empty-state">Không có dữ liệu cơ cấu.</div>`;
}

function renderTransit() {
  if (!officeSupportsModule("transit")) {
    qs("transitStatus").innerHTML = statusCard("Trạng thái", "Chờ Database", unavailableMessage("transit"), true);
    qs("transitMix").innerHTML = `<div class="empty-state">${unavailableMessage("transit")}</div>`;
    qs("routesTable").innerHTML = `<tr><td colspan="5" class="empty-state">${unavailableMessage("transit")}</td></tr>`;
    return;
  }

  const summary = state.summary || emptySummaryPayload();
  const mix = state.mix?.transit_mix || [];

  qs("transitStatus").innerHTML = [
    statusCard("Phạm vi đang xem", summary.scope_label || "-", "Áp dụng cho toàn bộ số liệu quá giang.", true),
    statusCard("Tổng túi quá giang", fmtNumber(summary.transit_bags || 0), "Số túi theo bộ lọc hiện tại."),
    statusCard("Bưu gửi / kg", `${fmtNumber(summary.transit_items || 0)} / ${fmtNumber(summary.transit_weight || 0)}`, "Số bưu gửi và khối lượng trong các túi."),
    statusCard("Dịch vụ nổi bật", summary.top_transit_service ? `${summary.top_transit_service.label} (${fmtNumber(summary.top_transit_service.value)})` : "Không có", `Số dịch vụ đang hiển thị: ${fmtNumber(mix.length)}`),
  ].join("");

  const maxMix = Math.max(...mix.map((row) => Number(row.SoTui || 0)), 1);
  qs("transitMix").innerHTML = mix.map((row) => `
    <div class="metric-row">
      <div class="metric-head"><strong>${row.ServiceCode}</strong><span>${fmtNumber(row.SoTui)}</span></div>
      <div class="metric-bar"><div class="metric-bar-fill" style="width:${(Number(row.SoTui || 0) / maxMix) * 100}%"></div></div>
    </div>
  `).join("") || `<div class="empty-state">Không có dữ liệu quá giang.</div>`;

  qs("routesTable").innerHTML = (state.routes || []).map((row) => `
    <tr>
      <td>${row.Tuyen}</td>
      <td>${row.ServiceCode}</td>
      <td>${fmtNumber(row.SoTui)}</td>
      <td>${fmtNumber(row.TongSoLuongBuuGui)}</td>
      <td>${fmtNumber(row.TongKhoiLuongKg)}</td>
    </tr>
  `).join("") || `<tr><td colspan="5" class="empty-state">Không có dữ liệu tuyến.</td></tr>`;
}

function renderTransport() {
  const payload = state.transport || emptyTransportPayload();
  const summary = payload.summary || {};
  const scopeNote = payload.error
    ? payload.error
    : `${payload.source_note || "-"}${payload.warning ? ` / ${payload.warning}` : ""}`;
  const warningCard = (Number(summary.row_count || 0) === 0) ? buildEmptyWarningCard(payload, "Không có dữ liệu vận chuyển") : "";

  qs("transportStatus").innerHTML = [
    warningCard,
    statusCard("Phạm vi dữ liệu", payload.scope_label || "Chưa có dữ liệu", scopeNote, true),
    statusCard("Tổng km", fmtNumber(summary.total_km || 0), `Đơn giá ${fmtMoney(payload.rate_per_km || 0)} / km • ${fmtNumber(summary.trip_count || 0)} chuyến`),
    statusCard("Tổng khối lượng", `${fmtNumber(summary.total_weight_kg || 0)} kg`, `Đơn giá ${fmtMoney(payload.rate_per_kg || 0)} / kg • ${fmtNumber(summary.driver_count || 0)} lái xe`),
    statusCard("Tiền km", fmtMoney(summary.km_wage || 0), `Top đơn vị: ${summary.top_unit || "-"}`),
    statusCard("Tiền kg", fmtMoney(summary.weight_wage || 0), `Đơn vị ${fmtNumber(summary.unit_count || 0)} • Đường thư ${fmtNumber(summary.route_count || 0)}`),
    statusCard("Tổng tiền", fmtMoney(summary.grand_total || 0), `Lái xe nổi bật: ${summary.top_driver || "-"}`),
  ].filter(Boolean).join("");

  qs("transportCompare").innerHTML = (payload.monthly_comparison || []).map((row) => `
    <article class="kpi ${String(row.Thang) === String(state.month) ? "scope" : ""}">
      <div class="kpi-label">Tháng ${String(row.Thang).padStart(2, "0")}/2026</div>
      <div class="kpi-value">${fmtNumber(row.total_km || 0)} km</div>
      <div class="kpi-note">Khối lượng ${fmtNumber(row.total_weight_kg || 0)} kg • Tổng tiền ${fmtMoney(row.grand_total || 0)}</div>
      <div class="kpi-meta">
        ${trendBadge(row.km_change_pct || 0, "Km")}
        ${trendBadge(row.wage_change_pct || 0, "Tiền")}
      </div>
    </article>
  `).join("") || `<div class="empty-state">${payload.warning || "Chưa có dữ liệu so sánh tháng VCC2."}</div>`;

  qs("transportUnitsTable").innerHTML = (payload.by_unit || []).map((row) => `
    <tr>
      <td><div class="table-primary">${row.unit_name}</div><div class="table-secondary">${fmtNumber(row.route_count)} đường thư • ${fmtNumber(row.driver_count)} lái xe</div></td>
      <td>${fmtNumber(row.route_count)}</td>
      <td>${fmtNumber(row.driver_count)}</td>
      <td>${fmtNumber(row.trip_count)}</td>
      <td>${fmtNumber(row.total_km)}</td>
      <td>${fmtNumber(row.total_weight_kg)}</td>
      <td>${fmtMoney(row.km_wage)}</td>
      <td>${fmtMoney(row.weight_wage)}</td>
      <td><strong>${fmtMoney(row.grand_total)}</strong></td>
    </tr>
  `).join("") || `<tr><td colspan="9" class="empty-state">${payload.warning || "Chưa có dữ liệu theo đơn vị vận hành."}</td></tr>`;

  qs("transportRoutesTable").innerHTML = (payload.by_route || []).map((row) => `
    <tr>
      <td><div class="table-primary">${row.route_name}</div><div class="table-secondary">${fmtNumber(row.trip_count)} chuyến trong kỳ</div></td>
      <td><div class="table-primary">${row.unit_name}</div></td>
      <td>${fmtNumber(row.driver_count)}</td>
      <td>${fmtNumber(row.trip_count)}</td>
      <td>${fmtNumber(row.total_km)}</td>
      <td>${fmtNumber(row.total_weight_kg)}</td>
      <td><strong>${fmtMoney(row.grand_total)}</strong></td>
    </tr>
  `).join("") || `<tr><td colspan="7" class="empty-state">${payload.warning || "Chưa có dữ liệu theo đường thư."}</td></tr>`;

  qs("transportDriversTable").innerHTML = (payload.by_driver || []).map((row) => `
    <tr>
      <td><div class="table-primary">${row.driver_name}</div><div class="table-secondary">${fmtNumber(row.trip_count)} chuyến • ${fmtNumber(row.route_count)} đường thư</div></td>
      <td><div class="table-primary">${row.primary_unit || "-"}</div></td>
      <td>${fmtNumber(row.unit_count)}</td>
      <td>${fmtNumber(row.route_count)}</td>
      <td>${fmtNumber(row.trip_count)}</td>
      <td>${fmtNumber(row.total_km)}</td>
      <td>${fmtNumber(row.total_weight_kg)}</td>
      <td><strong>${fmtMoney(row.grand_total)}</strong></td>
    </tr>
  `).join("") || `<tr><td colspan="8" class="empty-state">${payload.warning || "Chưa có dữ liệu theo lái xe."}</td></tr>`;
}

function renderCollectionMetric(targetId, rows = [], labelField) {
  const target = qs(targetId);
  if (!target) return;
  const maxValue = Math.max(...rows.map((row) => Number(row.total_items || 0)), 1);
  target.innerHTML = rows.map((row) => `
    <div class="metric-row">
      <div class="metric-head"><strong>${row[labelField] || "Khác"}</strong><span>${fmtNumber(row.total_items)}</span></div>
      <div class="metric-bar"><div class="metric-bar-fill" style="width:${(Number(row.total_items || 0) / maxValue) * 100}%"></div></div>
      <div class="metric-foot">${row.total_wage ? `Tiền công ${fmtMoney(row.total_wage)}` : "&nbsp;"}</div>
    </div>
  `).join("") || `<div class="empty-state">Không có dữ liệu.</div>`;
}

function renderCollection() {
  renderCollectionEnhanced();
  return;

  const payload = state.collection || emptyCollectionPayload();
  const summary = payload.summary || {};

  qs("collectionStatus").innerHTML = [
    statusCard("Phạm vi dữ liệu", payload.scope_label || "Chưa chọn tháng", `${payload.source_note || "-"}${payload.warning ? ` / ${payload.warning}` : ""}`, true),
    statusCard("Tổng sản lượng", fmtNumber(summary.total_items || 0), `Dòng tổng hợp: ${fmtNumber(summary.row_count || 0)}`),
    statusCard("<=2kg", fmtNumber(summary.total_under_2kg || 0), "Nhóm khối lượng đến 2kg."),
    statusCard(">2kg", fmtNumber(summary.total_over_2kg || 0), "Gồm 2-5kg, 5-10kg và >10kg."),
    statusCard("Hợp đồng nổi bật", summary.top_contract || "Chưa có", `Số dòng chi tiết: ${fmtNumber(summary.detail_count || 0)}`),
    statusCard("Phương tiện nổi bật", summary.top_vehicle || "Chưa có", "Top theo sản lượng thu gom."),
  ].join("");

  qs("collectionCompare").innerHTML = (payload.monthly_comparison || []).map((row) => `
    <article class="kpi ${String(row.Thang) === String(state.month) ? "scope" : ""}">
      <div class="kpi-label">Tháng ${String(row.Thang).padStart(2, "0")}/2026</div>
      <div class="kpi-value">${fmtNumber(row.total_items || 0)}</div>
      <div class="kpi-note">Biến động ${row.change_pct >= 0 ? "+" : ""}${row.change_pct || 0}% so với tháng trước</div>
    </article>
  `).join("") || `<div class="empty-state">${payload.warning || "Chưa có dữ liệu so sánh tháng Thu gom."}</div>`;

  renderCollectionMetric("collectionContractMix", payload.by_contract || [], "LoaiHopDong");
  renderCollectionMetric("collectionVehicleMix", payload.by_vehicle || [], "PhuongTien");

  qs("collectionDetailsTable").innerHTML = (payload.details || []).map((row) => `
    <tr>
      <td>${row.OfficeName || currentOfficeName()}</td>
      <td>${row.LoaiHopDong || "-"}</td>
      <td>${row.PhuongTien || "-"}</td>
      <td>${fmtNumber(row.Den2kgTong || 0)}</td>
      <td>${fmtNumber((Number(row.Tren2Den5kg || 0) + Number(row.Tren5Den10kg || 0) + Number(row.Tren10kg || 0)))}</td>
      <td><strong>${fmtNumber(row.TongSanLuong || 0)}</strong></td>
    </tr>
  `).join("") || `<tr><td colspan="6" class="empty-state">${payload.warning || "Chưa có dòng chi tiết Thu gom."}</td></tr>`;
}

function renderCollectionMetricEnhanced(targetId, rows = [], labelField) {
  const target = qs(targetId);
  if (!target) return;
  const maxValue = Math.max(...rows.map((row) => Number(row.total_items || 0)), 1);
  target.innerHTML = rows.map((row) => `
    <div class="metric-row">
      <div class="metric-head"><strong>${row[labelField] || "Khác"}</strong><span>${fmtNumber(row.total_items || 0)}</span></div>
      <div class="metric-bar"><div class="metric-bar-fill" style="width:${(Number(row.total_items || 0) / maxValue) * 100}%"></div></div>
      <div class="metric-foot">${row.total_wage ? `Tiền công ${fmtMoney(row.total_wage)}` : "&nbsp;"}</div>
    </div>
  `).join("") || `<div class="empty-state">Không có dữ liệu.</div>`;
}

function renderCollectionEnhanced() {
  const payload = state.collection || emptyCollectionPayload();
  const summary = payload.summary || {};
  const statusEl = qs("collectionStatus");
  const compareEl = qs("collectionCompare");
  const detailsTableEl = qs("collectionDetailsTable");
  const employeeWagesEl = qs("collectionEmployeeWagesTable");
  const otherOfficesEl = qs("collectionOtherOfficesTable");

  statusEl.innerHTML = [
    Number(summary.row_count || 0) === 0 ? buildEmptyWarningCard(payload, "Không có dữ liệu Thu gom") : "",
    statusCard("Phạm vi dữ liệu", payload.scope_label || "Chưa chọn tháng", `${payload.source_note || "-"}${payload.warning ? ` / ${payload.warning}` : ""}`, true),
    statusCard("Tổng sản lượng", fmtNumber(summary.total_items || 0), `Dòng tổng hợp: ${fmtNumber(summary.row_count || 0)}`),
    statusCard("<=2kg", fmtNumber(summary.total_under_2kg || 0), "Nhóm khối lượng đến 2kg."),
    statusCard(">2kg", fmtNumber(summary.total_over_2kg || 0), "Gồm 2-5kg, 5-10kg và >10kg."),
    statusCard("Tiền công", fmtMoney(summary.total_wage || 0), `Dòng tính công: ${fmtNumber(summary.priced_row_count || 0)} / Lao động: ${fmtNumber(summary.employee_count || 0)}`),
  ].filter(Boolean).join("");

  if (compareEl) {
    compareEl.innerHTML = (payload.monthly_comparison || []).map((row) => `
      <article class="kpi ${String(row.Thang) === String(state.month) ? "scope" : ""}">
        <div class="kpi-label">Tháng ${String(row.Thang).padStart(2, "0")}/2026</div>
        <div class="kpi-value">${fmtNumber(row.total_items || 0)}</div>
        <div class="kpi-note">Tiền công ${fmtMoney(row.total_wage || 0)} / Theo dõi biến động theo tháng.</div>
        <div class="kpi-meta">
          ${trendBadge(row.change_pct || 0, "Sản lượng")}
        </div>
      </article>
    `).join("") || `<div class="empty-state">${payload.warning || "Chưa có dữ liệu so sánh tháng Thu gom."}</div>`;
  }

  renderCollectionMetricEnhanced("collectionContractMix", payload.by_contract || [], "LoaiHopDong");
  renderCollectionMetricEnhanced("collectionVehicleMix", payload.by_vehicle || [], "PhuongTien");

  if (detailsTableEl) {
    detailsTableEl.innerHTML = (payload.details || []).map((row) => `
      <tr>
        <td><div class="table-primary">${row.OfficeName || currentOfficeName()}</div><div class="table-secondary">${row.MaTuyenThuGom || row.TenTuyenThuGom || "Dòng tổng hợp thu gom"}</div></td>
        <td><div class="table-primary">${row.LoaiHopDong || "-"}</div></td>
        <td><div class="table-primary">${row.PhuongTien || "-"}</div></td>
        <td>${fmtNumber(row.Den2kgTong || 0)}</td>
        <td>${fmtNumber((Number(row.Tren2Den5kg || 0) + Number(row.Tren5Den10kg || 0) + Number(row.Tren10kg || 0)))}</td>
        <td><strong>${fmtNumber(row.TongSanLuong || 0)}</strong><div class="muted">${fmtMoney(row.TongTienCong || 0)}</div></td>
      </tr>
    `).join("") || `<tr><td colspan="6" class="empty-state">${payload.warning || "Chưa có dòng chi tiết Thu gom."}</td></tr>`;
  }

  employeeWagesEl.innerHTML = (payload.employee_wages || []).map((row) => `
    <tr>
      <td><div class="table-primary">${row.EmployeeName || "-"}</div><div class="table-secondary">${row.SourceCode || currentOfficeName()}</div></td>
      <td>${row.EmployeeHRM || "-"}</td>
      <td>${row.LoaiHopDong || "-"}</td>
      <td>${row.PhuongTien || "-"}</td>
      <td>${fmtNumber(row.total_items || 0)}</td>
      <td><strong>${fmtMoney(row.total_wage || 0)}</strong><div class="muted">${row.total_items ? `${fmtMoney((row.total_wage || 0) / row.total_items)} / sản lượng` : "-"}</div></td>
    </tr>
  `).join("") || `<tr><td colspan="6" class="empty-state">Chưa có bảng tiền công lao động cho bộ lọc hiện tại.</td></tr>`;

  otherOfficesEl.innerHTML = (payload.other_offices || []).map((row) => `
    <tr>
      <td>${row.SourceCode || "-"}</td>
      <td><div class="table-primary">${row.OfficeName || "-"}</div><div class="table-secondary">Ngoài danh mục thống kê BCVH chính</div></td>
      <td>${fmtNumber(row.total_items || 0)}</td>
      <td>${fmtNumber(row.total_under_2kg || 0)}</td>
      <td>${fmtNumber(row.total_over_2kg || 0)}</td>
      <td><strong>${fmtMoney(row.total_wage || 0)}</strong></td>
    </tr>
  `).join("") || `<tr><td colspan="6" class="empty-state">Không có bưu cục ngoài danh mục trong kỳ này.</td></tr>`;
}

function renderDelivery() {
  const payload = state.delivery || emptyDeliveryPayload();
  const summary = payload.summary || {};
  const exportLink = qs("deliveryExportLink");
  if (exportLink) {
    if (state.month) {
      exportLink.href = `/api/download-report?office=${state.office}&kind=delivery&month=${state.month}`;
      exportLink.classList.remove("hidden");
    } else {
      exportLink.href = "#";
      exportLink.classList.add("hidden");
    }
  }

  qs("deliveryStatus").innerHTML = [
    Number(summary.row_count || 0) === 0 ? buildEmptyWarningCard(payload, "Không có dữ liệu Phát") : "",
    statusCard("Bưu cục vận hành", currentOfficeName(), payload.scope_label || "-", true),
    statusCard("Sản lượng phát", fmtNumber(summary.item_total || 0), payload.warning || `Số dòng chi tiết: ${fmtNumber(summary.row_count || 0)}`),
    statusCard("Tiền lương phát", fmtMoney(summary.total_wage || 0), `Lao động: ${fmtNumber(summary.employee_count || 0)} • Tuyến: ${fmtNumber(summary.route_count || 0)}`),
    statusCard("Điều chỉnh", fmtNumber(summary.adjustment_count || 0), `Top bưu tá: ${summary.top_employee || "-"} • Top tuyến: ${summary.top_route || "-"}`),
  ].filter(Boolean).join("");

  qs("deliveryMonthlyTable").innerHTML = (payload.monthly_comparison || []).map((row) => `
    <tr>
      <td>${String(row.Thang || "").padStart(2, "0")}/2026</td>
      <td>${fmtNumber(row.item_total || 0)}</td>
      <td><strong>${fmtMoney(row.total_wage || 0)}</strong></td>
      <td>${trendBadge(row.item_change_pct || 0, "SL")}</td>
      <td>${trendBadge(row.wage_change_pct || 0, "Lương")}</td>
    </tr>
  `).join("") || `<tr><td colspan="5" class="empty-state">${payload.warning || unavailableMessage("delivery")}</td></tr>`;

  qs("deliveryServiceTable").innerHTML = (payload.by_service || []).map((row) => `
    <tr>
      <td><div class="table-primary">${row.type_name_payroll || "-"}</div><div class="table-secondary">${row.service_name_payroll || "-"}</div></td>
      <td>${row.type_code_payroll || "-"}</td>
      <td>${fmtNumber(row.item_total || 0)}</td>
      <td>${fmtNumber(row.total_weight_kg || 0)}</td>
      <td><strong>${fmtMoney(row.total_wage || 0)}</strong></td>
    </tr>
  `).join("") || `<tr><td colspan="5" class="empty-state">${payload.warning || "Chưa có dịch vụ phát."}</td></tr>`;

  qs("deliveryRouteTable").innerHTML = (payload.by_route || []).map((row) => `
    <tr>
      <td>${row.route_code || "-"}</td>
      <td><div class="table-primary">${row.route_name || "-"}</div><div class="table-secondary">${row.route_group || "Chưa gán nhóm tuyến"}</div></td>
      <td>${row.route_group || "-"}</td>
      <td>${fmtNumber(row.employee_count || 0)}</td>
      <td>${fmtNumber(row.item_total || 0)}</td>
      <td>${fmtNumber(row.total_weight_kg || 0)}</td>
      <td><strong>${fmtMoney(row.total_wage || 0)}</strong></td>
    </tr>
  `).join("") || `<tr><td colspan="7" class="empty-state">${payload.warning || "Chưa có tuyến phát."}</td></tr>`;

  qs("deliveryEmployeeTable").innerHTML = (payload.by_employee || []).map((row) => `
    <tr>
      <td>${row.employee_hrm || "-"}</td>
      <td><div class="table-primary">${row.employee_name || "-"}</div><div class="table-secondary">${row.postman_code || "-"}</div></td>
      <td>${row.postman_code || "-"}</td>
      <td>${fmtNumber(row.route_count || 0)}</td>
      <td>${fmtNumber(row.item_total || 0)}</td>
      <td>${fmtNumber(row.total_weight_kg || 0)}</td>
      <td><strong>${fmtMoney(row.total_wage || 0)}</strong></td>
    </tr>
  `).join("") || `<tr><td colspan="7" class="empty-state">${payload.warning || "Chưa có lao động phát."}</td></tr>`;
}

function renderToday() {
  const today = state.today || emptyTodayPayload();
  const note = today.warning || `Trace phù hợp gần nhất: ${fmtDateTime(today.latest_item_relevant)}`;

  qs("todayStatus").innerHTML = [
    statusCard("Bưu cục", today.office_name || currentOfficeName(), `Ngày hiện tại: ${today.date_label || "-"}`, true),
    statusCard("Sản lượng hôm nay", fmtNumber(today.item_total || 0), note),
    statusCard("Túi quá giang hôm nay", fmtNumber(today.transit_bags || 0), `Trace phù hợp gần nhất: ${fmtDateTime(today.latest_transit_relevant)}`),
    statusCard("Bưu gửi quá giang", fmtNumber(today.transit_items || 0), `Cập nhật item bất kỳ: ${fmtDateTime(today.latest_item_any)} / Cập nhật túi bất kỳ: ${fmtDateTime(today.latest_transit_any)}`),
  ].join("");

  qs("todayShiftGrid").innerHTML = (today.shifts || []).map((shift) => `
    <article class="shift-card">
      <div class="shift-code">${shift.label}</div>
      <div class="shift-card-line"><span>Sản lượng</span><strong>${fmtNumber(shift.item_total)}</strong></div>
      <div class="shift-card-line"><span>Túi quá giang</span><strong>${fmtNumber(shift.transit_bags)}</strong></div>
      <div class="shift-card-line"><span>Bưu gửi quá giang</span><strong>${fmtNumber(shift.transit_items)}</strong></div>
    </article>
  `).join("") || `<div class="empty-state">${today.warning || "Chưa có dữ liệu hôm nay."}</div>`;
}

function renderWagesLegacy() {
  const payload = state.wages || null;
  if (!payload) {
    qs("wageStatus").innerHTML = `<div class="empty-state">Chưa có dữ liệu tiền lương.</div>`;
    qs("wageShiftGrid").innerHTML = "";
    qs("wageByDay").innerHTML = "";
    qs("wageProcessSummary").innerHTML = "";
    qs("wagePayrollTable").innerHTML = "";
    qs("wageLaborDirectoryTable").innerHTML = "";
    qs("wagePayrollV2Table").innerHTML = "";
    qs("wageVarianceTable").innerHTML = "";
    qs("wageEmployeeSelect").innerHTML = `<option value="">Chưa có lao động</option>`;
    qs("wagePayslipSummary").innerHTML = "";
    qs("wagePayslipProcessTable").innerHTML = "";
    qs("wageExportLink").classList.add("hidden");
    qs("wageV2ExportLink").classList.add("hidden");
    qs("wagePayslipExportLink").classList.add("hidden");
    return;
  }

  const offices = payload.offices || [];
  const selected = offices.find((item) => item.office_code === payload.selected_office) || offices[0];
  const payrollV2 = payload.payroll_v2 || {};
  const processNames = ["Khai thác", "Quá giang", "Thu gom", "Vận chuyển", "Phát"];
  const exportMonth = state.month || "";
  const exportLink = qs("wageExportLink");
  const exportV2Link = qs("wageV2ExportLink");
  const payslipLink = qs("wagePayslipExportLink");
  if (exportMonth) {
    exportLink.href = `/api/download-report?office=${state.office}&kind=payroll&month=${exportMonth}`;
    exportLink.classList.remove("hidden");
    exportV2Link.href = `/api/download-report?office=${state.office}&kind=payroll_v2&month=${exportMonth}`;
    exportV2Link.classList.remove("hidden");
  } else {
    exportLink.href = "#";
    exportLink.classList.add("hidden");
    exportV2Link.href = "#";
    exportV2Link.classList.add("hidden");
  }

  qs("wageStatus").innerHTML = offices.map((office) => {
    if (office.error) {
      return statusCard(office.office_name || office.office_code, "Chờ dữ liệu", office.error, true);
    }
    const total = office.totals || {};
    return statusCard(
      office.office_name || office.office_code,
      fmtMoney(total.grand_total),
      `Khai thác: ${fmtMoney(total.items_wage)} / Quá giang: ${fmtMoney(total.transit_wage)} (${fmtNumber(total.transit_weight_kg || 0)} kg) / Sản lượng: ${fmtNumber(total.items_count)} / Túi: ${fmtNumber(total.transit_bags)}`,
      true,
    );
  }).join("") || `<div class="empty-state">Không có dữ liệu tiền lương.</div>`;

  if (!selected || selected.error) {
    qs("wageShiftGrid").innerHTML = `<div class="empty-state">${selected?.error || "Chưa có dữ liệu theo ca."}</div>`;
    qs("wageByDay").innerHTML = `<tr><td colspan="4" class="empty-state">${selected?.error || "Chưa có dữ liệu theo ngày."}</td></tr>`;
  } else {
    qs("wageShiftGrid").innerHTML = (selected.by_shift || []).map((row) => `
      <article class="shift-card">
        <div class="shift-code">${row.label}</div>
        <div class="shift-card-line"><span>Tổng</span><strong>${fmtMoney(row.grand_total)}</strong></div>
        <div class="shift-card-line"><span>Khai thác</span><strong>${fmtMoney(row.items_wage)}</strong></div>
        <div class="shift-card-line"><span>Quá giang</span><strong>${fmtMoney(row.transit_wage)}</strong></div>
        <div class="shift-card-line"><span>Khối lượng</span><strong>${fmtNumber(row.transit_weight_kg || 0)} kg</strong></div>
      </article>
    `).join("") || `<div class="empty-state">Chưa có dữ liệu theo ca.</div>`;

    qs("wageByDay").innerHTML = (selected.by_day || []).map((row) => `
      <tr>
        <td>Ngày ${row.day}</td>
        <td>${fmtMoney(row.items_wage)}</td>
        <td>${fmtMoney(row.transit_wage)} (${fmtNumber(row.transit_weight_kg || 0)} kg)</td>
        <td><strong>${fmtMoney(row.grand_total)}</strong></td>
      </tr>
    `).join("") || `<tr><td colspan="4" class="empty-state">Chưa có dữ liệu theo ngày.</td></tr>`;
  }

  qs("wageProcessSummary").innerHTML = (payload.payroll_summary || []).map((row) => `
    <tr>
      <td>${row.office_name || row.office_code || "-"}</td>
      <td>${row.process_name || "-"}</td>
      <td>${fmtNumber(row.employee_count || 0)}</td>
      <td>${fmtNumber(row.total_output || 0)}</td>
      <td>${fmtNumber(row.total_weight_kg || 0)}</td>
      <td>${fmtNumber(row.total_trips || 0)}</td>
      <td><strong>${fmtMoney(row.total_wage || 0)}</strong></td>
      <td>${row.note || "-"}</td>
    </tr>
  `).join("") || `<tr><td colspan="8" class="empty-state">Chưa có bảng tổng hợp công đoạn.</td></tr>`;

  qs("wagePayrollTable").innerHTML = (payload.payroll_rows || []).map((row) => `
    <tr>
      <td>${row.office_name || row.office_code || "-"}</td>
      <td>${row.process_name || "-"}</td>
      <td>${row.employee_name || "-"}</td>
      <td>${fmtEmployeeCode(row.employee_code)}</td>
      <td>${[row.contract_type || "", row.vehicle || ""].filter(Boolean).join(" / ") || "-"}</td>
      <td>${fmtNumber(row.output_count || 0)}</td>
      <td>${fmtNumber(row.weight_kg || 0)}</td>
      <td>${fmtNumber(row.trip_count || 0)} / ${fmtNumber(row.bag_count || 0)}</td>
      <td><strong>${fmtMoney(row.wage || 0)}</strong></td>
      <td>${row.note || "-"}</td>
    </tr>
  `).join("") || `<tr><td colspan="10" class="empty-state">Chưa có bảng chi tiết lao động.</td></tr>`;

  qs("wageLaborDirectoryTable").innerHTML = (payrollV2.labor_directory || []).map((row) => `
    <tr>
      <td>${fmtEmployeeCode(row.employee_code, row.is_unallocated)}</td>
      <td>
        <div class="table-primary">${row.employee_name || "-"}</div>
        <div class="table-secondary">${row.is_unallocated ? "Dòng tổng chưa phân bổ cá nhân" : (row.phone || "Chưa có số điện thoại")}</div>
      </td>
      <td>${row.office_name || "-"}</td>
      <td>${row.phone || "-"}</td>
      <td>${row.job_title || "-"}</td>
      <td>${row.contract_type || "-"}</td>
      <td>${row.process_guess || "-"}</td>
    </tr>
  `).join("") || `<tr><td colspan="7" class="empty-state">Chưa có danh mục lao động cho kỳ lương này.</td></tr>`;

  function processCell(row, processName) {
    const info = row.process_summary?.[processName] || {};
    const output = Number(info.output_count || 0);
    const kg = Number(info.total_weight_kg || 0);
    const trips = Number(info.total_trips || 0);
    const wage = Number(info.wage || 0);
    if (!output && !kg && !trips && !wage) {
      return `<div class="table-secondary">-</div>`;
    }
    const metricBits = [];
    if (output) metricBits.push(`${fmtNumber(output)} SL`);
    if (kg) metricBits.push(`${fmtNumber(kg)} kg`);
    if (trips) metricBits.push(`${fmtNumber(trips)} chuyến`);
    return `
      <div class="table-primary">${fmtMoney(wage)}</div>
      <div class="table-secondary">${metricBits.join(" • ") || "Không phát sinh sản lượng"}</div>
    `;
  }

  qs("wagePayrollV2Table").innerHTML = (payrollV2.payroll_rows || []).map((row) => `
    <tr>
      <td>
        <div class="table-primary">${row.employee_name || "-"}</div>
        <div class="table-secondary">
          ${fmtHrmCode(row.employee_code, "Chưa có mã")} • ${row.process_guess || "Chưa gắn công đoạn"}
          ${row.is_unallocated ? " • Chưa phân bổ cá nhân" : ""}
        </div>
      </td>
      <td>${processCell(row, processNames[0])}</td>
      <td>${processCell(row, processNames[1])}</td>
      <td>${processCell(row, processNames[2])}</td>
      <td>${processCell(row, processNames[3])}</td>
      <td>${processCell(row, processNames[4])}</td>
      <td>
        <div class="table-primary">${fmtMoney(row.total_wage || 0)}</div>
        <div class="table-secondary">${row.contract_type || row.job_title || "-"}</div>
      </td>
      <td>${fmtMoney(row.previous_total_wage || 0)}</td>
      <td>
        <div class="table-primary">${fmtMoney(row.delta_wage || 0)}</div>
        <div class="table-secondary">${fmtPct(row.delta_pct || 0)}</div>
      </td>
      <td>${row.explanation || "-"}</td>
    </tr>
  `).join("") || `<tr><td colspan="10" class="empty-state">Chưa có bảng lương V2 theo lao động.</td></tr>`;

  qs("wageVarianceTable").innerHTML = (payrollV2.variance_rows || []).map((row) => `
    <tr>
      <td>
        <div class="table-primary">${row.employee_name || "-"}</div>
        <div class="table-secondary">${fmtEmployeeCode(row.employee_code, row.is_unallocated)}</div>
      </td>
      <td>
        <div class="table-primary">${row.job_title || row.process_guess || "-"}</div>
        <div class="table-secondary">${row.contract_type || row.office_name || ""}</div>
      </td>
      <td>${processCell(row, processNames[0])}</td>
      <td>${processCell(row, processNames[1])}</td>
      <td>${processCell(row, processNames[2])}</td>
      <td>${processCell(row, processNames[3])}</td>
      <td>${processCell(row, processNames[4])}</td>
      <td>${fmtMoney(row.total_wage || 0)}</td>
      <td>${fmtMoney(row.previous_total_wage || 0)}</td>
      <td>
        <div class="table-primary">${fmtMoney(row.delta_wage || 0)}</div>
        <div class="table-secondary">${fmtPct(row.delta_pct || 0)}</div>
      </td>
      <td>${row.explanation || "-"}</td>
    </tr>
  `).join("") || `<tr><td colspan="11" class="empty-state">Chưa có dữ liệu biến động lương.</td></tr>`;

  const employeeOptions = payrollV2.payslip_options || [];
  const availableEmployeeKeys = new Set(employeeOptions.map((row) => row.employee_key));
  if (!state.selectedPayrollEmployee || !availableEmployeeKeys.has(state.selectedPayrollEmployee)) {
    state.selectedPayrollEmployee = payrollV2.selected_employee_key || employeeOptions[0]?.employee_key || "";
  }
  qs("wageEmployeeSelect").innerHTML = employeeOptions.map((row) => `
    <option value="${row.employee_key}">
      ${(row.employee_name || row.employee_label || "Chưa rõ")} ${row.employee_code ? `• ${fmtHrmCode(row.employee_code, "")}` : ""}${row.is_unallocated ? " • Chưa phân bổ" : ""}
    </option>
  `).join("") || `<option value="">Chưa có lao động</option>`;
  qs("wageEmployeeSelect").value = state.selectedPayrollEmployee || "";

  const selectedPayslip = payrollV2.selected_payslip || null;
  if (selectedPayslip?.employee_key && exportMonth) {
    payslipLink.href = `/api/download-payslip?office=${state.office}&month=${exportMonth}&employee_key=${encodeURIComponent(selectedPayslip.employee_key)}`;
    payslipLink.classList.remove("hidden");
  } else {
    payslipLink.href = "#";
    payslipLink.classList.add("hidden");
  }

  qs("wagePayslipSummary").innerHTML = selectedPayslip ? [
    `<div class="payslip-preview">
      <div><strong>Bưu điện thành phố Huế</strong></div>
      <div>Địa chỉ: 08 Hoàng Hoa Thám, Phường Thuận Hóa, TP Huế</div>
      <h3>PHIẾU LƯƠNG</h3>
      <div>Ngày in phiếu lương: ${new Date().toLocaleDateString("vi-VN")} • Kỳ lương: ${state.month ? `Tháng ${String(state.month).padStart(2, "0")}/2026` : "-"}</div>
    </div>`,
    statusCard("Người lao động", selectedPayslip.employee_name || "-", `${fmtHrmCode(selectedPayslip.employee_code, "Chưa có mã")} • ${selectedPayslip.job_title || selectedPayslip.process_guess || "-"}`, true),
    statusCard("Tổng lương kỳ này", fmtMoney(selectedPayslip.total_wage || 0), `Kỳ trước: ${fmtMoney(selectedPayslip.previous_total_wage || 0)}`),
    statusCard("Chênh lệch", fmtMoney(selectedPayslip.delta_wage || 0), `Biến động: ${fmtPct(selectedPayslip.delta_pct || 0)}`),
    statusCard("Giải thích", selectedPayslip.contract_type || "Theo sản lượng", selectedPayslip.explanation || "Chưa có giải thích"),
  ].join("") : `<div class="empty-state">Chọn người lao động để xem phiếu lương.</div>`;

  qs("wagePayslipProcessTable").innerHTML = (selectedPayslip?.process_rows || []).filter((row) => Number(row.wage || 0) > 0).map((row) => `
    <tr>
      <td>${row.process_name || "-"}</td>
      <td>${fmtNumber(row.output_count || 0)}</td>
      <td>${fmtNumber(row.total_weight_kg || 0)}</td>
      <td>${fmtNumber(row.total_trips || 0)}</td>
      <td>${fmtMoney(row.wage || 0)}</td>
      <td>${fmtMoney(row.previous_wage || 0)}</td>
      <td>${fmtMoney(row.delta_wage || 0)}</td>
      <td>${row.note || "-"}</td>
    </tr>
  `).join("") || `<tr><td colspan="8" class="empty-state">Phiếu lương này chưa có chi tiết công đoạn.</td></tr>`;
}

function downloadUnitLabel(kind) {
  if (kind === "transport") {
    return "km";
  }
  if (kind === "transit") {
    return "túi";
  }
  if (kind === "collection") {
    return "sản lượng";
  }
  if (kind === "payroll") {
    return "lao động";
  }
  if (kind === "payroll_v2") {
    return "lao động";
  }
  return "bưu gửi";
}

function renderDownloadsLegacy() {
  const rows = state.downloads || [];
  const kindOptions = Array.from(new Map(rows.map((row) => [row.kind, row.kind_label])).entries())
    .map(([kind, kind_label]) => ({ kind, kind_label }));

  if (!kindOptions.length) {
    qs("downloadKindFilter").innerHTML = `<option value="">Chưa có báo cáo</option>`;
    qs("downloadPeriodFilter").innerHTML = `<option value="">Chưa có kỳ báo cáo</option>`;
    qs("downloadSelectionSummary").innerHTML = `<div class="empty-state">Chưa có báo cáo để tải.</div>`;
    qs("downloadGroupList").innerHTML = "";
    const downloadBtn = qs("downloadNowBtn");
    downloadBtn.href = "#";
    downloadBtn.classList.add("hidden");
    return;
  }

  const hasSelectedKind = kindOptions.some((option) => option.kind === state.selectedDownloadKind);
  if (!hasSelectedKind) {
    const preferredKind = state.activeModule === "wages" ? "payroll_v2" : state.activeModule;
    state.selectedDownloadKind = kindOptions.find((option) => option.kind === preferredKind)?.kind || kindOptions[0].kind;
  }

  const rowsByKind = rows.filter((row) => row.kind === state.selectedDownloadKind);
  const periodOptions = rowsByKind
    .slice()
    .sort((a, b) => Number(a.month || 0) - Number(b.month || 0))
    .map((row) => ({ value: String(row.month || ""), label: row.period_label }));

  const hasSelectedMonth = periodOptions.some((option) => option.value === String(state.selectedDownloadMonth || ""));
  if (!hasSelectedMonth) {
    state.selectedDownloadMonth = periodOptions.find((option) => option.value === String(state.month || ""))?.value || periodOptions[0]?.value || "";
  }

  const selectedRow = rowsByKind.find((row) => String(row.month || "") === String(state.selectedDownloadMonth || "")) || rowsByKind[0] || null;
  const selectedKindLabel = kindOptions.find((option) => option.kind === state.selectedDownloadKind)?.kind_label || "";

  qs("downloadKindFilter").innerHTML = kindOptions
    .map((option) => `<option value="${option.kind}">${option.kind_label}</option>`)
    .join("");
  qs("downloadPeriodFilter").innerHTML = periodOptions
    .map((option) => `<option value="${option.value}">${option.label}</option>`)
    .join("");
  qs("downloadKindFilter").value = state.selectedDownloadKind;
  qs("downloadPeriodFilter").value = String(state.selectedDownloadMonth || "");

  const downloadBtn = qs("downloadNowBtn");
  if (selectedRow) {
    downloadBtn.href = selectedRow.download_url;
    downloadBtn.classList.remove("hidden");
    downloadBtn.textContent = `Tải ${selectedKindLabel.toLowerCase()}`;
  } else {
    downloadBtn.href = "#";
    downloadBtn.classList.add("hidden");
  }

  qs("downloadSelectionSummary").innerHTML = selectedRow ? [
    statusCard("Nhóm báo cáo", selectedKindLabel, `Bưu cục: ${currentOfficeName()}`, true),
    statusCard("Kỳ tải", selectedRow.period_label || "-", `${fmtNumber(selectedRow.count || 0)} ${downloadUnitLabel(selectedRow.kind)}${selectedRow.count_note ? ` • ${selectedRow.count_note}` : ""}`),
    statusCard("Tệp tải", selectedRow.kind_label || "-", "Nhấn nút tải để tải đúng báo cáo đã chọn."),
  ].join("") : `<div class="empty-state">Không có báo cáo phù hợp với bộ chọn hiện tại.</div>`;

  qs("downloadGroupList").innerHTML = kindOptions.map((option) => {
    const optionRows = rows.filter((row) => row.kind === option.kind);
    const monthsText = optionRows.map((row) => row.period_label).join(", ");
    return `
      <article class="kpi ${option.kind === state.selectedDownloadKind ? "scope" : ""}">
        <div class="kpi-label">${option.kind_label}</div>
        <div class="kpi-value">${fmtNumber(optionRows.length)}</div>
        <div class="kpi-note">Kỳ hiện có: ${monthsText || "-"}</div>
      </article>
    `;
  }).join("");
  saveUiPrefs();
}

function renderOverview() {
  const supported = officeSupportsModule("overview");
  const payload = supported ? (state.overview || emptyOverviewPayload()) : emptyOverviewPayload();
  const kpis = payload.kpis || {};
  const comparison = state.monthlyComparison || [];

  qs("kpiGrid").innerHTML = [
    statusCard("Bưu cục vận hành", payload.office_name || currentOfficeName(), supported ? `Trace khai thác: ${fmtDateTime(kpis.latest_item_relevant)}` : unavailableMessage("overview"), true),
    statusCard("Sản lượng khai thác", fmtNumber(kpis.item_total || 0), supported ? "Tổng bưu gửi theo phạm vi lọc đang xem." : "Chờ Database khai thác."),
    statusCard("Túi quá giang", fmtNumber(kpis.transit_bags || 0), supported ? `Bưu gửi trong túi: ${fmtNumber(kpis.transit_items || 0)}` : "Chờ Database quá giang."),
    statusCard("Khối lượng quá giang", `${fmtNumber(kpis.transit_weight || 0)} kg`, supported ? `Trace quá giang: ${fmtDateTime(kpis.latest_transit_relevant)}` : "Chưa có dữ liệu."),
    statusCard("Mật độ vận hành", supported ? `${fmtNumber((kpis.item_total || 0) + (kpis.transit_items || 0))}` : "-", supported ? "Gộp khai thác và bưu gửi quá giang trong kỳ." : "Chưa có dữ liệu."),
    statusCard("Cập nhật hệ thống", fmtDateTime(kpis.latest_item_relevant), supported ? `Mốc gần nhất của quá giang: ${fmtDateTime(kpis.latest_transit_relevant)}` : "Chưa có mốc cập nhật từ SQL."),
  ].join("");

  qs("monthlyCompare").innerHTML = supported
    ? comparison.map((row) => `
        <article class="kpi ${String(row.Thang) === String(state.month) ? "scope" : ""}">
          <div class="kpi-label">Tháng ${String(row.Thang).padStart(2, "0")}/2026</div>
          <div class="kpi-value">${fmtNumber(row.item_total)}</div>
          <div class="kpi-note">Quá giang ${fmtNumber(row.transit_bags || 0)} túi</div>
          <div class="kpi-meta">
            ${trendBadge(row.item_change_pct || 0, "Sản lượng")}
            ${trendBadge(row.transit_change_pct || 0, "Quá giang")}
          </div>
        </article>
      `).join("") || `<div class="empty-state">Chưa có dữ liệu so sánh tháng.</div>`
    : `<div class="empty-state">${unavailableMessage("overview")}</div>`;

  qs("shiftCards").innerHTML = supported
    ? (payload.shift_cards || []).map((card) => `
        <article class="shift-card">
          <div class="shift-code">${card.label}</div>
          <div class="shift-volume">${fmtNumber(card.item_volume)}</div>
          <div class="muted">Tỷ trọng bưu gửi ${card.item_share}%</div>
          ${progressBar(card.item_share || 0)}
          <div class="shift-card-line"><span>Túi quá giang</span><strong>${fmtNumber(card.transit_bags)}</strong></div>
          <div class="shift-card-line"><span>Tỷ trọng quá giang</span><strong>${card.transit_bag_share}%</strong></div>
          ${progressBar(card.transit_bag_share || 0, "transit")}
          <div class="shift-card-line"><span>Bưu gửi quá giang</span><strong>${fmtNumber(card.transit_items)}</strong></div>
        </article>
      `).join("") || `<div class="empty-state">Chưa có dữ liệu theo ca.</div>`
    : `<div class="empty-state">${unavailableMessage("overview")}</div>`;

  const chartEl = qs("monthlyTrendChart");
  if (!chartEl) {
    return;
  }
  if (!supported || !comparison.length) {
    chartEl.innerHTML = `<div class="empty-state">${supported ? "Chưa có dữ liệu biểu đồ theo tháng." : unavailableMessage("overview")}</div>`;
    return;
  }

  const maxItem = Math.max(...comparison.map((row) => Number(row.item_total || 0)), 1);
  const maxTransit = Math.max(...comparison.map((row) => Number(row.transit_bags || 0)), 1);
  chartEl.innerHTML = comparison.map((row) => `
    <div class="daily-row">
      <div class="daily-label">Tháng ${String(row.Thang).padStart(2, "0")}/2026</div>
      <div class="stack">
        <div class="stack-line">
          <div class="stack-tag">SL</div>
          <div class="bar-track"><div class="bar-fill items" style="width:${(Number(row.item_total || 0) / maxItem) * 100}%"></div></div>
          <div class="bar-value">${fmtNumber(row.item_total || 0)}</div>
        </div>
        <div class="stack-line">
          <div class="stack-tag">QG</div>
          <div class="bar-track"><div class="bar-fill transit" style="width:${(Number(row.transit_bags || 0) / maxTransit) * 100}%"></div></div>
          <div class="bar-value">${fmtNumber(row.transit_bags || 0)}</div>
        </div>
      </div>
    </div>
  `).join("");
}

function renderLabor() {
  const payload = state.labor || { rows: [], count: 0 };
  const summaryEl = qs("laborSummary");
  const tableEl = qs("laborTable");
  if (!summaryEl || !tableEl) {
    return;
  }

  summaryEl.innerHTML = [
    statusCard("Bưu cục", payload.office_name || currentOfficeName(), "Danh sách lao động trực thuộc bưu cục đang chọn.", true),
    statusCard("Tổng lao động", fmtNumber(payload.count || 0), payload.error || "Sắp xếp theo tên lao động và mã HRM."),
  ].join("");

  tableEl.innerHTML = (payload.rows || []).map((row) => `
      <tr>
        <td>${row.office_name || "-"}</td>
        <td>${fmtEmployeeCode(row.employee_code)}</td>
        <td>${row.employee_name || "-"}</td>
        <td>${fmtPhoneNumber(row.phone || "")}</td>
        <td>${row.job_title || "-"}</td>
      </tr>
    `).join("") || `<tr><td colspan="5" class="empty-state">Chưa có lao động trực thuộc bưu cục này.</td></tr>`;
}

function attendanceRoleMeta(role) {
  if (role === "CA_TRUONG") {
    return { label: "Ca trưởng", defaultCoefficient: 1.2, min: 0, max: 1.2 };
  }
  return { label: "Khai thác viên", defaultCoefficient: 1.0, min: 0.7, max: 1.0 };
}

function validateAttendance530100DraftRow(row) {
  const issues = [];
  const coefficient = Number(row.quality_coefficient);
  if (!row.date) issues.push("Thiếu ngày");
  if (!["CA1", "CA2", "CA3"].includes(row.shift_code)) issues.push("Ca không hợp lệ");
  if (!row.employee_key) issues.push("Chưa chọn lao động");
  if (!["CA_TRUONG", "KTV"].includes(row.role)) issues.push("Vai trò không hợp lệ");
  if (Number.isNaN(coefficient)) {
    issues.push("Hệ số không hợp lệ");
  } else if (row.role === "CA_TRUONG" && coefficient > 1.2) {
    issues.push("Ca trưởng tối đa 1.2");
  } else if (row.role === "KTV" && (coefficient < 0.7 || coefficient > 1.0)) {
    issues.push("KTV phải từ 0.7 đến 1.0");
  }
  return {
    valid_status: issues.length ? "ERROR" : "VALID",
    validation_message: issues.join("; "),
  };
}

function normalizeAttendance530100DraftRows() {
  state.attendance530100DraftRows = (state.attendance530100DraftRows || []).map((row) => ({
    ...row,
    ...validateAttendance530100DraftRow(row),
  }));
}

function renderAttendance530100() {
  const statusEl = qs("attendance530100Status");
  const tableEl = qs("attendance530100Table");
  const warningsEl = qs("attendance530100Warnings");
  const historyEl = qs("attendance530100History");
  const yearEl = qs("attendanceYearFilter");
  const monthEl = qs("attendanceMonthFilter");
  const laborInfoEl = qs("attendanceLaborInfo");
  const exportBtn = qs("attendanceExportBtn");
  const saveBtn = qs("attendanceSaveBtn");
  const templateBtn = qs("attendanceTemplateBtn");
  const addRowBtn = qs("attendanceAddRowBtn");
  const lockBtn = qs("attendanceLockBtn");
  const unlockBtn = qs("attendanceUnlockBtn");
  const historyBtn = qs("attendanceHistoryBtn");
  const previewBtn = qs("attendancePreviewBtn");
  const previewExportBtn = qs("attendancePreviewExportBtn");
  const comparisonBtn = qs("attendanceComparisonBtn");
  const comparisonExportBtn = qs("attendanceComparisonExportBtn");
  const allocationMethodEl = qs("attendanceAllocationMethod");
  if (!statusEl || !tableEl) return;

  if (!canAccessAttendance530100()) {
    statusEl.innerHTML = statusCard("Trạng thái", "Không có quyền", "Chỉ tài khoản được phân quyền bưu cục 530100 mới dùng được biểu này.", true);
    tableEl.innerHTML = `<tr><td colspan="10" class="empty-state">Tài khoản hiện tại không có quyền sử dụng chấm công 530100.</td></tr>`;
    warningsEl.innerHTML = "";
    historyEl.innerHTML = "";
    renderAttendance530100Preview();
    renderAttendance530100Comparison();
    return;
  }

  const labor = state.attendance530100Labor || { rows: [], count: 0 };
  const payload = state.attendance530100 || { rows: [], warnings: [] };
  const statusPayload = state.attendance530100Status || {};
  const draftRows = state.attendance530100DraftRows || [];
  const monthStatus = statusPayload.status || payload.status || "DRAFT";
  const isLocked = monthStatus === "LOCKED";
  const canAdmin = isAttendance530100Admin();
  const years = [2025, 2026, 2027, 2028];
  yearEl.innerHTML = years.map((year) => `<option value="${year}">${year}</option>`).join("");
  yearEl.value = state.attendance530100Year;
  monthEl.innerHTML = Array.from({ length: 12 }, (_, index) => {
    const month = index + 1;
    return `<option value="${month}">Tháng ${String(month).padStart(2, "0")}</option>`;
  }).join("");
  monthEl.value = String(state.attendance530100Month);
  laborInfoEl.textContent = labor.warning || `Danh sách lao động 530100: ${fmtNumber(labor.count || 0)} người.`;
  exportBtn.href = `/api/attendance/530100/export?year=${encodeURIComponent(state.attendance530100Year)}&month=${encodeURIComponent(state.attendance530100Month)}`;
  saveBtn.disabled = isLocked;
  templateBtn.disabled = isLocked;
  addRowBtn.disabled = isLocked;
  lockBtn.disabled = isLocked || !canAdmin;
  unlockBtn.disabled = !isLocked || !canAdmin;
  lockBtn.classList.toggle("hidden", !canAdmin);
  unlockBtn.classList.toggle("hidden", !canAdmin);
  historyBtn.disabled = false;
  if (previewBtn) previewBtn.disabled = false;
  if (comparisonBtn) comparisonBtn.disabled = false;
  if (allocationMethodEl) {
    allocationMethodEl.value = state.attendance530100AllocationMethod || "A1_COEFFICIENT_WEIGHTED";
  }
  if (previewExportBtn) {
    previewExportBtn.href = `/api/attendance/530100/wage-preview/export?month=${encodeURIComponent(currentAttendance530100MonthKey())}&allocation_method=${encodeURIComponent(state.attendance530100AllocationMethod || "A1_COEFFICIENT_WEIGHTED")}`;
  }
  if (comparisonExportBtn) {
    comparisonExportBtn.href = `/api/attendance/530100/allocation-comparison/export?month=${encodeURIComponent(currentAttendance530100MonthKey())}`;
  }

  statusEl.innerHTML = [
    statusCard("Bưu cục", "530100", "Chỉ áp dụng cho KTC1 Huế 1.", true),
    statusCard("Tháng làm việc", `Tháng ${String(state.attendance530100Month).padStart(2, "0")}/${state.attendance530100Year}`, "Có 3 ca cố định mỗi ngày."),
    statusCard("Lao động 530100", fmtNumber(labor.count || 0), labor.warning || "Nguồn danh sách lao động lấy từ service lao động hiện có."),
    statusCard("Trạng thái", monthStatus, isLocked ? `Khóa bởi ${statusPayload.locked_by || payload.locked_by || "-"} lúc ${fmtDateTime(statusPayload.locked_at || payload.locked_at)}` : "Có thể chỉnh sửa và lưu."),
    statusCard("Dòng chấm công", fmtNumber(draftRows.length), `Đã lưu kỳ này: ${fmtNumber(payload.count || 0)} dòng.`),
  ].join("");

  const warningItems = [];
  if (isLocked) {
    warningItems.push("Tháng đang LOCKED. Chỉ được xem và xuất Excel.");
  } else if (monthStatus === "UNLOCKED") {
    warningItems.push(`Tháng đã được mở khóa. Lý do: ${statusPayload.unlock_reason || payload.unlock_reason || "Chưa có ghi chú"}`);
  }
  warningItems.push(...(payload.warnings || []));
  if (payload.warning) warningItems.push(payload.warning);
  if (labor.warning) warningItems.push(labor.warning);
  if (state.attendance530100UiError) warningItems.push(state.attendance530100UiError);
  warningsEl.innerHTML = warningItems.length
    ? `<div class="message-box warn">${warningItems.map((item) => `<div>${item}</div>`).join("")}</div>`
    : "";
  historyEl.innerHTML = (state.attendance530100History || []).length
    ? `<div class="status-box compact"><div class="panel-label">Lịch sử tháng ${currentAttendance530100MonthKey()}</div>${state.attendance530100History.slice(0, 6).map((item) => `<div class="muted">${fmtDateTime(item.timestamp)} • ${item.action} • ${item.user || "-"}${item.reason ? ` • ${item.reason}` : ""}</div>`).join("")}</div>`
    : "";

  const employeeOptions = (labor.rows || []).map((row) => `<option value="${row.employee_key}">${row.employee_name}${row.employee_code ? ` • ${fmtHrmCode(row.employee_code, "")}` : ""}</option>`).join("");
  const leaderOptions = `<option value="">-- Chọn --</option>${(labor.rows || []).map((row) => `<option value="${row.employee_name}">${row.employee_name}</option>`).join("")}`;
  tableEl.innerHTML = draftRows.length ? draftRows.map((row, index) => `
    <tr data-row-index="${index}">
      <td><input data-field="date" type="date" value="${row.date || ""}" ${isLocked ? "disabled" : ""}></td>
      <td>
        <select data-field="shift_code" ${isLocked ? "disabled" : ""}>
          <option value="CA1" ${row.shift_code === "CA1" ? "selected" : ""}>Ca 1</option>
          <option value="CA2" ${row.shift_code === "CA2" ? "selected" : ""}>Ca 2</option>
          <option value="CA3" ${row.shift_code === "CA3" ? "selected" : ""}>Ca 3</option>
        </select>
      </td>
      <td>${row.shift_time || "-"}</td>
      <td>
        <select data-field="employee_key" ${isLocked ? "disabled" : ""}>
          <option value="">-- Chọn lao động --</option>
          ${employeeOptions.replace(`value="${row.employee_key}"`, `value="${row.employee_key}" selected`)}
        </select>
      </td>
      <td>
        <select data-field="role" ${isLocked ? "disabled" : ""}>
          <option value="CA_TRUONG" ${row.role === "CA_TRUONG" ? "selected" : ""}>Ca trưởng</option>
          <option value="KTV" ${row.role === "KTV" ? "selected" : ""}>KTV</option>
        </select>
      </td>
      <td>
        <select data-field="shift_leader_name" ${isLocked ? "disabled" : ""}>
          ${leaderOptions.replace(`value="${row.shift_leader_name}"`, `value="${row.shift_leader_name}" selected`)}
        </select>
      </td>
      <td><input data-field="quality_coefficient" type="number" min="0" max="1.2" step="0.1" value="${row.quality_coefficient ?? ""}" ${isLocked ? "disabled" : ""}></td>
      <td><input data-field="note" type="text" value="${row.note || ""}" ${isLocked ? "disabled" : ""}></td>
      <td><span class="status-pill ${row.valid_status === "VALID" ? "ok" : (row.valid_status === "WARNING" ? "warn" : "error")}">${row.valid_status || "-"}</span><div class="table-secondary">${row.validation_message || ""}</div></td>
      <td><button class="button ghost" type="button" data-action="delete-attendance-row" data-row-index="${index}" ${isLocked ? "disabled" : ""}>Xóa</button></td>
    </tr>
  `).join("") : `<tr><td colspan="10" class="empty-state">Chưa có dòng chấm công. Hãy tạo mẫu tháng hoặc thêm dòng mới.</td></tr>`;

  if (isLocked) {
    return;
  }

  tableEl.querySelectorAll("input[data-field], select[data-field]").forEach((input) => {
    input.addEventListener("change", (event) => {
      const rowIndex = Number(event.target.closest("tr")?.dataset.rowIndex || -1);
      const field = event.target.dataset.field;
      if (rowIndex < 0 || !field) return;
      const row = { ...(state.attendance530100DraftRows[rowIndex] || {}) };
      row[field] = event.target.value;
      if (field === "shift_code") {
        row.shift_name = event.target.value === "CA1" ? "Ca 1" : event.target.value === "CA2" ? "Ca 2" : "Ca 3";
        row.shift_time = event.target.value === "CA1" ? "05h00-13h00" : event.target.value === "CA2" ? "13h00-21h00" : "21h00-05h00";
      }
      if (field === "employee_key") {
        const selected = (labor.rows || []).find((item) => item.employee_key === event.target.value);
        row.employee_key = selected?.employee_key || "";
        row.employee_code = selected?.employee_code || "";
        row.employee_name = selected?.employee_name || "";
        if (!row.shift_leader_name && row.role === "CA_TRUONG") {
          row.shift_leader_name = selected?.employee_name || "";
        }
      }
      if (field === "role" && !String(row.quality_coefficient || "").trim()) {
        row.quality_coefficient = attendanceRoleMeta(event.target.value).defaultCoefficient;
      }
      state.attendance530100DraftRows[rowIndex] = row;
      normalizeAttendance530100DraftRows();
      renderAttendance530100();
    });
  });

  tableEl.querySelectorAll("[data-action='delete-attendance-row']").forEach((button) => {
    button.addEventListener("click", () => {
      const rowIndex = Number(button.dataset.rowIndex || -1);
      if (rowIndex < 0) return;
      state.attendance530100DraftRows.splice(rowIndex, 1);
      normalizeAttendance530100DraftRows();
      renderAttendance530100();
    });
  });

  renderAttendance530100Preview();
  renderAttendance530100Comparison();
}

function renderAttendance530100Preview() {
  const statusEl = qs("attendance530100PreviewStatus");
  const warningsEl = qs("attendance530100PreviewWarnings");
  const tableEl = qs("attendance530100PreviewTable");
  if (!statusEl || !warningsEl || !tableEl) return;

  if (!canAccessAttendance530100()) {
    statusEl.innerHTML = statusCard("Preview l\u01b0\u01a1ng", "Kh\u00f4ng c\u00f3 quy\u1ec1n", "Ch\u1ec9 user 530100 ho\u1eb7c admin \u0111\u01b0\u1ee3c xem preview l\u01b0\u01a1ng.", true);
    warningsEl.innerHTML = "";
    tableEl.innerHTML = `<tr><td colspan="17" class="empty-state">Kh\u00f4ng c\u00f3 quy\u1ec1n xem preview l\u01b0\u01a1ng.</td></tr>`;
    return;
  }

  const payload = state.attendance530100Preview;
  if (!payload) {
    statusEl.innerHTML = [
      statusCard("Preview l\u01b0\u01a1ng", "Ch\u01b0a t\u1ea3i", "B\u1ea5m 'Xem preview l\u01b0\u01a1ng' \u0111\u1ec3 \u0111\u1ed1i chi\u1ebfu ch\u1ea5m c\u00f4ng v\u1edbi l\u01b0\u01a1ng hi\u1ec7n c\u00f3.", true),
      statusCard("Ph\u1ea1m vi", "530100", "Ch\u1ec9 l\u00e0 d\u1eef li\u1ec7u preview, ch\u01b0a ghi v\u00e0o l\u01b0\u01a1ng ch\u00ednh."),
      statusCard("Th\u00e1ng", currentAttendance530100MonthKey(), "Ch\u1ec9 d\u00f9ng \u0111\u1ec3 ki\u1ec3m tra tr\u01b0\u1edbc khi t\u00ednh ch\u00ednh th\u1ee9c."),
    ].join("");
    warningsEl.innerHTML = state.attendance530100PreviewError
      ? `<div class="message-box warn"><div>${state.attendance530100PreviewError}</div></div>`
      : `<div class="status-box compact"><div class="panel-label">L\u01b0u \u00fd</div><div class="muted">Preview l\u01b0\u01a1ng \u1edf ch\u1ebf \u0111\u1ed9 ch\u1ec9 \u0111\u1ecdc. Kh\u00f4ng ghi v\u00e0o payroll, kh\u00f4ng s\u1eeda \u0111\u01a1n gi\u00e1, kh\u00f4ng s\u1eeda schema.</div></div>`;
    tableEl.innerHTML = `<tr><td colspan="17" class="empty-state">Ch\u01b0a c\u00f3 d\u1eef li\u1ec7u preview. B\u1ea5m "Xem preview l\u01b0\u01a1ng" \u0111\u1ec3 t\u1ea3i.</td></tr>`;
    return;
  }

  const summary = payload.summary || {};
  const reconciliationMismatchCount = (summary.payroll_only_count || 0) + (summary.unallocated_count || 0);
  const payrollSourceStatus = summary.payroll_source_status || "UNKNOWN";
  const possibleMatchCount = summary.possible_match_count || 0;
  const allocationMethod = payload.allocation_method || summary.allocation_method || state.attendance530100AllocationMethod || "A1_COEFFICIENT_WEIGHTED";
  const allocationStatus = summary.allocation_status || "NO_AMOUNT";
  statusEl.innerHTML = [
    statusCard("Tr\u1ea1ng th\u00e1i th\u00e1ng", payload.month_status || "DRAFT", payload.month_status === "LOCKED" ? "C\u00f3 th\u1ec3 d\u00f9ng \u0111\u1ec3 \u0111\u1ed1i chi\u1ebfu \u1ed5n \u0111\u1ecbnh h\u01a1n." : "D\u1eef li\u1ec7u ch\u1ea5m c\u00f4ng ch\u01b0a ch\u1ed1t, ch\u1ec9 xem th\u1eed.", true),
    statusCard("Matched", fmtNumber(summary.matched_employee_count || 0), `Ch\u1ea5m c\u00f4ng ${fmtNumber(summary.attendance_employee_count || 0)} \u2022 L\u01b0\u01a1ng ${fmtNumber(summary.payroll_employee_count || 0)}`),
    statusCard("Attendance-only", fmtNumber(summary.attendance_only_count || 0), "C\u00f3 trong ch\u1ea5m c\u00f4ng nh\u01b0ng ch\u01b0a th\u1ea5y trong l\u01b0\u01a1ng hi\u1ec7n c\u00f3."),
    statusCard("Attendance-only \u0111\u00e3 lo\u1ea1i tr\u1eeb", fmtNumber(summary.attendance_only_excluded_count || 0), `C\u1ea7n r\u00e0 so\u00e1t ${fmtNumber(summary.attendance_only_needs_review_count || 0)} attendance-only.`),
    statusCard("Payroll-only", fmtNumber(summary.payroll_only_count || 0), "C\u00f3 trong l\u01b0\u01a1ng hi\u1ec7n c\u00f3 nh\u01b0ng ch\u01b0a th\u1ea5y trong ch\u1ea5m c\u00f4ng."),
    statusCard("Payroll source status", payrollSourceStatus, `Raw ${fmtNumber(summary.payroll_raw_row_count || 0)} \u2022 Ca nhan ${fmtNumber(summary.payroll_employee_row_count || 0)} \u2022 Unallocated ${fmtNumber(summary.payroll_unallocated_row_count || 0)}`),
    statusCard("Payroll-only \u0111\u00e3 lo\u1ea1i tr\u1eeb", fmtNumber(summary.payroll_only_excluded_count || 0), `C\u1ea7n r\u00e0 so\u00e1t ${fmtNumber(summary.payroll_only_needs_review_count || 0)} lao \u0111\u1ed9ng payroll-only.`),
    statusCard("Unallocated", fmtNumber(summary.unallocated_count || 0), "D\u00f2ng l\u01b0\u01a1ng t\u1ed5ng h\u1ee3p ch\u01b0a ph\u00e2n b\u1ed5 c\u00e1 nh\u00e2n."),
    statusCard("Unallocated \u0111\u00e3 lo\u1ea1i tr\u1eeb", fmtNumber(summary.unallocated_excluded_count || 0), `C\u1ea7n r\u00e0 so\u00e1t ${fmtNumber(summary.unallocated_needs_review_count || 0)} d\u00f2ng unallocated.`),
    statusCard("Possible matches", fmtNumber(possibleMatchCount), `Manual match da ap dung ${fmtNumber(summary.manual_matches_applied_count || 0)} cap.`),
    statusCard("Warning count", fmtNumber(summary.warning_count || 0), `Error ${fmtNumber(summary.error_count || 0)} \u2022 L\u1ec7ch c\u1ea7n \u0111\u1ed1i so\u00e1t ${fmtNumber(reconciliationMismatchCount)}`),
    statusCard("T\u1ed5ng l\u01b0\u01a1ng hi\u1ec7n c\u00f3", fmtMoney(summary.current_wage_total || 0), `Payroll ca nhan ${fmtMoney(summary.payroll_personal_amount || 0)} \u2022 Unallocated ${fmtMoney(summary.payroll_unallocated_amount || 0)}`),
    statusCard("Allocation method", allocationMethodLabel(allocationMethod), `Tong tien chua phan bo ${fmtMoney(summary.allocation_total_amount || 0)}`),
    statusCard("Allocation status", allocationStatus, `Allocated ${fmtMoney(summary.allocation_allocated_total || 0)} \u2022 NV ${fmtNumber(summary.allocation_employee_count || 0)}`),
    statusCard("Allocation rounding", fmtMoney(summary.allocation_rounding_difference || 0), `Warnings ${fmtNumber(summary.allocation_warning_count || 0)}`),
    statusCard("Formula status", summary.preview_formula_status || "PENDING_APPROVAL", "Ch\u01b0a c\u00f3 c\u00f4ng th\u1ee9c t\u00ednh ti\u1ec1n preview \u0111\u01b0\u1ee3c duy\u1ec7t. Hi\u1ec7n ch\u1ec9 \u0111\u1ed1i chi\u1ebfu d\u1eef li\u1ec7u ch\u1ea5m c\u00f4ng v\u00e0 l\u01b0\u01a1ng hi\u1ec7n c\u00f3."),
    statusCard("Reconciliation ready", summary.reconciliation_ready ? "C\u00f3" : "Kh\u00f4ng", summary.reconciliation_ready ? "\u0110\u00e3 s\u1eb5n s\u00e0ng b\u01b0\u1edbc \u0111\u1ed1i chi\u1ebfu ti\u1ebfp theo." : "Ch\u01b0a \u0111\u1ee7 \u0111i\u1ec1u ki\u1ec7n ch\u1ecdn c\u00f4ng th\u1ee9c t\u00ednh ti\u1ec1n."),
  ].join("");

  const warningItems = [];
  warningItems.push("\u0110\u00e2y l\u00e0 preview ph\u00e2n b\u1ed5, ch\u01b0a ghi v\u00e0o l\u01b0\u01a1ng ch\u00ednh.");
  if (allocationStatus === "PREVIEW_ONLY") {
    warningItems.push("Preview ph\u00e2n b\u1ed5 ch\u01b0a ghi v\u00e0o l\u01b0\u01a1ng ch\u00ednh.");
  }
  if (allocationStatus === "CANNOT_ALLOCATE_ZERO_WEIGHT") {
    warningItems.push("Khong the phan bo preview vi tong trong so bang 0.");
  }
  if (allocationStatus === "NO_AMOUNT") {
    warningItems.push("Khong co tong tien unallocated de phan bo preview.");
  }
  if ((summary.preview_formula_status || "") === "PENDING_APPROVAL") {
    warningItems.push("Ch\u01b0a c\u00f3 c\u00f4ng th\u1ee9c t\u00ednh ti\u1ec1n preview \u0111\u01b0\u1ee3c duy\u1ec7t. Hi\u1ec7n ch\u1ec9 \u0111\u1ed1i chi\u1ebfu d\u1eef li\u1ec7u ch\u1ea5m c\u00f4ng v\u00e0 l\u01b0\u01a1ng hi\u1ec7n c\u00f3.");
  }
  if ((summary.payroll_only_count || 0) > 0 || (summary.unallocated_count || 0) > 0) {
    warningItems.push("C\u1ea7n \u0111\u1ed1i so\u00e1t d\u1eef li\u1ec7u tr\u01b0\u1edbc khi ch\u1ecdn c\u00f4ng th\u1ee9c t\u00ednh ti\u1ec1n.");
  }
  if ((summary.payroll_total_amount || 0) > 0 && (summary.payroll_employee_row_count || 0) === 0) {
    warningItems.push("Payroll co tien nhung khong co dong ca nhan; matched = 0 trong truong hop nay khong duoc xem la loi cham cong.");
  }
  if (possibleMatchCount > 0) {
    warningItems.push(`Co ${fmtNumber(possibleMatchCount)} possible match. Khong auto-match; can xac nhan nghiep vu hoac tao manual employee match rule.`);
  }
  if (!summary.reconciliation_ready) {
    warningItems.push("Ch\u01b0a s\u1eb5n s\u00e0ng ch\u1ecdn c\u00f4ng th\u1ee9c t\u00ednh ti\u1ec1n. C\u1ea7n ph\u00e2n lo\u1ea1i h\u1ebft payroll-only/unallocated v\u00e0 kh\u00f3a th\u00e1ng ch\u1ea5m c\u00f4ng.");
    warningItems.push("Xu\u1ea5t template \u0111\u1ed1i so\u00e1t, ph\u00e2n lo\u1ea1i payroll-only/unallocated, import rule r\u1ed3i ki\u1ec3m tra l\u1ea1i.");
  }
  if ((summary.attendance_only_needs_review_count || 0) > 0) {
    warningItems.push("C\u1ea7n ph\u00e2n lo\u1ea1i attendance-only tr\u01b0\u1edbc khi s\u1eb5n s\u00e0ng ch\u1ecdn c\u00f4ng th\u1ee9c.");
  }
  warningItems.push(...(payload.warnings || []));
  warningItems.push(...(payload.reconciliation_reasons || []));
  if (state.attendance530100PreviewError) warningItems.push(state.attendance530100PreviewError);
  warningsEl.innerHTML = warningItems.length
    ? `<div class="message-box warn"><div><strong>\u0110\u00e2y l\u00e0 preview ph\u00e2n b\u1ed5, ch\u01b0a ghi v\u00e0o l\u01b0\u01a1ng ch\u00ednh.</strong></div>${warningItems.slice(1).map((item) => `<div>${item}</div>`).join("")}</div>`
    : "";

  const rows = payload.rows || [];
  tableEl.innerHTML = rows.length
    ? rows.map((row) => `
      <tr>
        <td>${fmtHrmCode(row.employee_code, "-")}</td>
        <td><div class="table-primary">${row.employee_name || "-"}</div><div class="table-secondary">${row.role_summary || "-"}</div></td>
        <td>${row.attendance_status || "-"}</td>
        <td>${fmtNumber(row.shift_count || 0)}</td>
        <td>${fmtNumber(row.ca1_count || 0)}</td>
        <td>${fmtNumber(row.ca2_count || 0)}</td>
        <td>${fmtNumber(row.ca3_count || 0)}</td>
        <td>${row.coefficient_min ?? "-"}</td>
        <td>${row.coefficient_max ?? "-"}</td>
        <td>${row.coefficient_avg ?? "-"}</td>
        <td>${row.coefficient_sum ?? "-"}</td>
        <td>${row.allocation_weight == null ? "-" : fmtNumber(row.allocation_weight)}</td>
        <td>${row.allocation_ratio == null ? "-" : fmtNumber(row.allocation_ratio)}</td>
        <td>${row.wage_current_amount == null ? "-" : fmtMoney(row.wage_current_amount)}</td>
        <td>${row.allocated_preview_amount == null ? "-" : fmtMoney(row.allocated_preview_amount)}</td>
        <td>${row.difference_amount == null ? "-" : fmtMoney(row.difference_amount)}</td>
        <td><div class="table-secondary">${[row.preview_note, row.allocation_note].filter(Boolean).join(" ") || "-"}</div></td>
      </tr>
    `).join("")
    : `<tr><td colspan="17" class="empty-state">Kh\u00f4ng c\u00f3 d\u1eef li\u1ec7u preview cho th\u00e1ng \u0111ang ch\u1ecdn.</td></tr>`;
}

function renderAttendance530100Comparison() {
  const statusEl = qs("attendance530100ComparisonStatus");
  const warningsEl = qs("attendance530100ComparisonWarnings");
  const tableEl = qs("attendance530100ComparisonTable");
  if (!statusEl || !warningsEl || !tableEl) return;

  if (!canAccessAttendance530100()) {
    statusEl.innerHTML = statusCard("So sánh A1/A2", "Không có quyền", "Chỉ user 530100 hoặc admin được xem.", true);
    warningsEl.innerHTML = "";
    tableEl.innerHTML = `<tr><td colspan="13" class="empty-state">Không có quyền xem so sánh A1/A2.</td></tr>`;
    return;
  }

  const payload = state.attendance530100Comparison;
  if (!payload) {
    statusEl.innerHTML = [
      statusCard("So sánh A1/A2", "Chưa tải", "Bấm 'So sánh A1/A2' để đối chiếu hai phương án phân bổ.", true),
      statusCard("Phạm vi", "530100", "Chỉ là dữ liệu preview, chưa ghi vào lương chính."),
      statusCard("Tháng", currentAttendance530100MonthKey(), "Không tự chọn công thức chính thức."),
    ].join("");
    warningsEl.innerHTML = state.attendance530100ComparisonError
      ? `<div class="message-box warn"><div>${state.attendance530100ComparisonError}</div></div>`
      : `<div class="status-box compact"><div class="panel-label">Lưu ý</div><div class="muted">Đây là so sánh preview, chưa ghi vào lương chính.</div></div>`;
    tableEl.innerHTML = `<tr><td colspan="13" class="empty-state">Chưa có dữ liệu so sánh. Bấm "So sánh A1/A2" để tải.</td></tr>`;
    return;
  }

  const summary = payload.summary || {};
  const recommendation = payload.recommendation || {};
  const readiness = payload.readiness || {};
  statusEl.innerHTML = [
    statusCard("Tháng", payload.month || currentAttendance530100MonthKey(), summary.month_status || "-", true),
    statusCard("Tổng tiền đối chiếu", fmtMoney(summary.total_amount || 0), `Nhân sự ${fmtNumber(summary.employee_count || 0)}`),
    statusCard("A1 total", fmtMoney(summary.a1_total || 0), `Làm tròn ${fmtMoney(summary.a1_rounding_difference || 0)}`),
    statusCard("A2 total", fmtMoney(summary.a2_total || 0), `Làm tròn ${fmtMoney(summary.a2_rounding_difference || 0)}`),
    statusCard("NV thay đổi", fmtNumber(summary.employees_changed_count || 0), `Max +${fmtMoney(summary.max_positive_difference || 0)} • Min ${fmtMoney(summary.max_negative_difference || 0)}`),
    statusCard("Attendance-only rà soát", fmtNumber(readiness.attendance_only_needs_review_count || 0), `Đã loại trừ ${fmtNumber(readiness.attendance_only_excluded_count || 0)}`),
    statusCard("Unallocated rà soát", fmtNumber(readiness.unallocated_needs_review_count || 0), `Đã loại trừ ${fmtNumber(readiness.unallocated_excluded_count || 0)}`),
    statusCard("ReadyForReview", readiness.ready_for_review ? "Có" : "Không", readiness.ready_for_review ? "Đủ điều kiện để trình review." : "Còn điều kiện chặn cần xử lý."),
    statusCard("Recommendation", recommendation.recommendation_status || "NOT_READY", readiness.ready_for_review && recommendation.recommended_method ? allocationMethodLabel(recommendation.recommended_method) : "Chưa hiển thị gợi ý chọn chính thức"),
  ].join("");

  const warningItems = [
    "Đây là so sánh preview, chưa ghi vào lương chính.",
    ...(payload.warnings || []),
    ...(recommendation.reasons || []),
    ...((readiness.blocking_reasons || []).map((item) => `Blocking: ${item}`)),
    ...((readiness.next_actions || []).map((item) => `Next: ${item}`)),
  ];
  if (state.attendance530100ComparisonError) warningItems.push(state.attendance530100ComparisonError);
  warningsEl.innerHTML = warningItems.length
    ? `<div class="message-box warn"><div><strong>Đây là so sánh preview, chưa ghi vào lương chính.</strong></div>${warningItems.slice(1).map((item) => `<div>${item}</div>`).join("")}</div>`
    : "";

  const rows = payload.rows || [];
  tableEl.innerHTML = rows.length
    ? rows.map((row) => `
      <tr>
        <td>${fmtHrmCode(row.employee_code, "-")}</td>
        <td><div class="table-primary">${row.employee_name || "-"}</div><div class="table-secondary">${row.role_summary || "-"}</div></td>
        <td>${fmtNumber(row.shift_count || 0)}</td>
        <td>${row.coefficient_sum ?? "-"}</td>
        <td>${fmtNumber(row.a1_weight || 0)}</td>
        <td>${fmtNumber(row.a1_ratio || 0)}</td>
        <td>${fmtMoney(row.a1_amount || 0)}</td>
        <td>${fmtNumber(row.a2_weight || 0)}</td>
        <td>${fmtNumber(row.a2_ratio || 0)}</td>
        <td>${fmtMoney(row.a2_amount || 0)}</td>
        <td>${fmtMoney(row.difference_a1_minus_a2 || 0)}</td>
        <td>${fmtNumber(row.difference_percent || 0)}%</td>
        <td><div class="table-secondary">${row.note || "-"}</div></td>
      </tr>
    `).join("")
    : `<tr><td colspan="13" class="empty-state">Không có dữ liệu so sánh A1/A2 cho tháng đang chọn.</td></tr>`;
}

function renderWages() {
  const payload = state.wages || null;
  const statusEl = qs("wageStatus");
  const processEl = qs("wageProcessSummary");
  const varianceEl = qs("wageVarianceTable");
  const employeeSelect = qs("wageEmployeeSelect");
  const payslipSummary = qs("wagePayslipSummary");
  const payslipTable = qs("wagePayslipProcessTable");
  const exportV2Link = qs("wageV2ExportLink");
  const payslipLink = qs("wagePayslipExportLink");
  if (!statusEl || !processEl || !varianceEl || !employeeSelect || !payslipSummary || !payslipTable || !exportV2Link || !payslipLink) {
    return;
  }

  if (!payload) {
    statusEl.innerHTML = `<div class="empty-state">Chưa có dữ liệu tiền lương.</div>`;
    processEl.innerHTML = `<tr><td colspan="9" class="empty-state">Chưa có dữ liệu.</td></tr>`;
    varianceEl.innerHTML = `<tr><td colspan="11" class="empty-state">Chưa có dữ liệu.</td></tr>`;
    employeeSelect.innerHTML = `<option value="">Chưa có lao động</option>`;
    payslipSummary.innerHTML = `<div class="empty-state">Chưa có phiếu lương.</div>`;
    payslipTable.innerHTML = `<tr><td colspan="7" class="empty-state">Chưa có chi tiết công đoạn.</td></tr>`;
    exportV2Link.classList.add("hidden");
    payslipLink.classList.add("hidden");
    return;
  }

  const payrollV2 = payload.payroll_v2 || {};
  const exportMonth = state.month || "";
  const processRows = (payload.payroll_summary || []).filter((row) => (row.office_code || "") === state.office);

  if (exportMonth) {
    exportV2Link.href = `/api/download-report?office=${state.office}&kind=payroll_v2&month=${exportMonth}`;
    exportV2Link.classList.remove("hidden");
  } else {
    exportV2Link.href = "#";
    exportV2Link.classList.add("hidden");
  }

  statusEl.innerHTML = [
    statusCard("Bưu cục", payrollV2.office_name || currentOfficeName(), `Kỳ lương ${state.month ? `tháng ${String(state.month).padStart(2, "0")}/2026` : "đang chọn"}`, true),
    statusCard("Tổng tiền lương", fmtMoney(payrollV2.summary?.grand_total_wage || 0), `Lao động phát sinh: ${fmtNumber(payrollV2.summary?.active_payroll_labor || 0)}`),
    statusCard("Lương chưa phân bổ", fmtMoney(payrollV2.summary?.unallocated_total_wage || 0), "Áp dụng cho công đoạn chưa có dữ liệu phân bổ cá nhân."),
    statusCard("Danh mục lao động", fmtNumber(payrollV2.summary?.total_labor || 0), payrollV2.labor_error || "Nguồn từ file lao động hiện có."),
  ].join("");

  processEl.innerHTML = processRows.map((row) => `
    <tr>
      <td>${row.process_name || "-"}</td>
      <td>${currentOfficeName()}</td>
      <td>${state.month ? `Tháng ${String(state.month).padStart(2, "0")}/2026` : "-"}</td>
      <td>${fmtNumber(row.employee_count || 0)}</td>
      <td>${fmtNumber(row.total_output || 0)}</td>
      <td>${fmtNumber(row.total_weight_kg || 0)}</td>
      <td>${fmtNumber(row.total_trips || 0)}</td>
      <td><strong>${fmtMoney(row.total_wage || 0)}</strong></td>
      <td>${row.note || "-"}</td>
    </tr>
  `).join("") || `<tr><td colspan="9" class="empty-state">Chưa có dữ liệu lương công đoạn cho bưu cục này.</td></tr>`;

  function wageProcessCell(row, processName) {
    const info = row.process_summary?.[processName] || {};
    const output = Number(info.output_count || 0);
    const kg = Number(info.total_weight_kg || 0);
    const trips = Number(info.total_trips || 0);
    const wage = Number(info.wage || 0);
    if (!output && !kg && !trips && !wage) {
      return `<div class="table-secondary">-</div>`;
    }
    const metricBits = [];
    if (output) metricBits.push(`${fmtNumber(output)} SL`);
    if (kg) metricBits.push(`${fmtNumber(kg)} kg`);
    if (trips) metricBits.push(`${fmtNumber(trips)} chuyến`);
    return `<div class="table-primary">${fmtMoney(wage)}</div><div class="table-secondary">${metricBits.join(" • ") || "-"}</div>`;
  }

  const wageProcessNames = ["Khai thác", "Quá giang", "Thu gom", "Vận chuyển", "Phát"];
  varianceEl.innerHTML = (payrollV2.variance_rows || []).map((row) => `
    <tr>
      <td><div class="table-primary">${row.employee_name || "-"}</div><div class="table-secondary">${fmtEmployeeCode(row.employee_code, row.is_unallocated)}</div></td>
      <td><div class="table-primary">${row.job_title || row.process_guess || "-"}</div><div class="table-secondary">${row.contract_type || ""}</div></td>
      <td>${wageProcessCell(row, wageProcessNames[0])}</td>
      <td>${wageProcessCell(row, wageProcessNames[1])}</td>
      <td>${wageProcessCell(row, wageProcessNames[2])}</td>
      <td>${wageProcessCell(row, wageProcessNames[3])}</td>
      <td>${wageProcessCell(row, wageProcessNames[4])}</td>
      <td><strong>${fmtMoney(row.total_wage || 0)}</strong></td>
      <td>${fmtMoney(row.previous_total_wage || 0)}</td>
      <td><div class="table-primary">${fmtMoney(row.delta_wage || 0)}</div><div class="table-secondary">${fmtPct(row.delta_pct || 0)}</div></td>
      <td>${row.explanation || "-"}</td>
    </tr>
  `).join("") || `<tr><td colspan="11" class="empty-state">Chưa có dữ liệu biến động lương.</td></tr>`;

  const employeeOptions = payrollV2.payslip_options || [];
  const availableKeys = new Set(employeeOptions.map((row) => row.employee_key));
  if (!state.selectedPayrollEmployee || !availableKeys.has(state.selectedPayrollEmployee)) {
    state.selectedPayrollEmployee = payrollV2.selected_employee_key || employeeOptions[0]?.employee_key || "";
  }

  employeeSelect.innerHTML = employeeOptions.map((row) => `
    <option value="${row.employee_key}">
      ${(row.employee_name || row.employee_label || "Chưa rõ")}${row.employee_code ? ` • ${fmtHrmCode(row.employee_code, "")}` : ""}${row.is_unallocated ? " • Chưa phân bổ" : ""}
    </option>
  `).join("") || `<option value="">Chưa có lao động</option>`;
  employeeSelect.value = state.selectedPayrollEmployee || "";

  const payslip = payrollV2.selected_payslip || null;
  if (payslip?.employee_key && exportMonth) {
    payslipLink.href = `/api/download-payslip?office=${state.office}&month=${exportMonth}&employee_key=${encodeURIComponent(payslip.employee_key)}`;
    payslipLink.classList.remove("hidden");
  } else {
    payslipLink.href = "#";
    payslipLink.classList.add("hidden");
  }

  if (!payslip) {
    payslipSummary.innerHTML = `<div class="empty-state">Chọn lao động để xem phiếu lương.</div>`;
    payslipTable.innerHTML = `<tr><td colspan="7" class="empty-state">Chưa có chi tiết công đoạn.</td></tr>`;
    return;
  }

  const processDetails = payslip.process_rows || [];
  const incomeRows = processDetails
    .filter((row) => Number(row.wage || 0) !== 0)
    .map((row, index) => ({ stt: index + 1, label: `Lương ${row.process_name}`, value: fmtMoney(row.wage || 0) }));
  while (incomeRows.length < 6) {
    incomeRows.push({ stt: incomeRows.length + 1, label: "", value: "" });
  }
  const totalIncome = processDetails.reduce((sum, row) => sum + Number(row.wage || 0), 0);
  const deductionRows = [
    { stt: 1, label: "Bảo hiểm bắt buộc", value: "" },
    { stt: "1.1", label: "Bảo hiểm xã hội (8%)", value: "" },
    { stt: "1.2", label: "Bảo hiểm y tế (1,5%)", value: "" },
    { stt: "1.3", label: "Bảo hiểm thất nghiệp (1%)", value: "" },
    { stt: 2, label: "Thuế thu nhập cá nhân", value: "" },
    { stt: 3, label: "Tạm ứng", value: "" },
    { stt: 4, label: "Khác", value: "" },
  ];

  payslipSummary.innerHTML = `
    <div class="payslip-paper">
      <table class="payslip-table">
        <tbody>
          <tr><td colspan="6" class="payslip-company"><strong>Công ty</strong> ...............................</td></tr>
          <tr><td colspan="6" class="payslip-company"><strong>Địa chỉ</strong> ................................</td></tr>
          <tr><td colspan="6" class="payslip-title">PHIẾU LƯƠNG</td></tr>
          <tr><td colspan="6" class="payslip-date">Ngày ..... tháng ..... năm .....</td></tr>
          <tr>
            <td class="payslip-label">Mã nhân viên</td><td>${fmtEmployeeCode(payslip.employee_code)}</td>
            <td class="payslip-label">Bưu cục</td><td>${payrollV2.office_name || currentOfficeName()}</td>
            <td class="payslip-label">Lương đóng BHBB</td><td></td>
          </tr>
          <tr>
            <td class="payslip-label">Họ và tên</td><td>${payslip.employee_name || "-"}</td>
            <td class="payslip-label">Số điện thoại</td><td>${fmtPhoneNumber(payslip.phone || "")}</td>
            <td class="payslip-label">Ngày công đi làm</td><td></td>
          </tr>
          <tr>
            <td class="payslip-label">Chức danh</td><td>${payslip.job_title || payslip.process_guess || "-"}</td>
            <td class="payslip-label">Loại hợp đồng</td><td>${payslip.contract_type || "-"}</td>
            <td class="payslip-label">Ngày công chuẩn</td><td></td>
          </tr>
        </tbody>
      </table>
      <div class="payslip-split">
        <table class="payslip-table">
          <thead><tr><th>STT</th><th>Các khoản thu nhập</th><th>Số tiền</th></tr></thead>
          <tbody>
            ${incomeRows.map((row) => `<tr><td>${row.stt}</td><td>${row.label}</td><td>${row.value}</td></tr>`).join("")}
            <tr class="payslip-total"><td colspan="2">Tổng cộng</td><td>${fmtMoney(totalIncome)}</td></tr>
          </tbody>
        </table>
        <table class="payslip-table">
          <thead><tr><th>STT</th><th>Các khoản trừ vào lương</th><th>Số tiền</th></tr></thead>
          <tbody>
            ${deductionRows.map((row) => `<tr><td>${row.stt}</td><td>${row.label}</td><td>${row.value}</td></tr>`).join("")}
            <tr class="payslip-total"><td colspan="2">Tổng cộng</td><td></td></tr>
          </tbody>
        </table>
      </div>
      <table class="payslip-table">
        <tbody>
          <tr class="payslip-net"><td>Tổng số tiền lương thực nhận</td><td>${fmtMoney(totalIncome)}</td></tr>
          <tr><td>Bằng chữ</td><td>${payslip.explanation || ""}</td></tr>
        </tbody>
      </table>
      <div class="payslip-sign">
        <div><strong>Người lập phiếu</strong><div class="table-secondary">Ký và ghi rõ họ tên</div></div>
        <div><strong>Người nhận tiền</strong><div class="table-secondary">Ký và ghi rõ họ tên</div></div>
      </div>
    </div>
  `;

  payslipTable.innerHTML = processDetails.map((row) => `
    <tr>
      <td>${row.process_name || "-"}</td>
      <td>${fmtNumber(row.output_count || 0)}</td>
      <td>${fmtNumber(row.total_weight_kg || 0)}</td>
      <td>${fmtNumber(row.total_trips || 0)}</td>
      <td>${fmtMoney(row.wage || 0)}</td>
      <td>${fmtMoney(row.previous_wage || 0)}</td>
      <td>${fmtMoney(row.delta_wage || 0)}</td>
    </tr>
  `).join("") || `<tr><td colspan="7" class="empty-state">Phiếu lương này chưa có chi tiết công đoạn.</td></tr>`;
}

function renderDownloads() {
  const rows = (state.downloads || []).slice().sort((a, b) => Number(a.month || 0) - Number(b.month || 0));
  const officeSelect = qs("downloadOfficeFilter");
  const periodSelect = qs("downloadPeriodFilter");
  const summaryEl = qs("downloadSelectionSummary");
  const listEl = qs("downloadGroupList");
  const downloadBtn = qs("downloadNowBtn");
  if (!officeSelect || !periodSelect || !summaryEl || !listEl || !downloadBtn) {
    return;
  }

  officeSelect.innerHTML = (state.filters?.offices || [])
    .map((office) => `<option value="${office.code}">${office.name}</option>`)
    .join("");
  officeSelect.value = state.office;

  if (!rows.length) {
    periodSelect.innerHTML = `<option value="">Chưa có kỳ báo cáo</option>`;
    summaryEl.innerHTML = `<div class="empty-state">Chưa có file tổng hợp để tải.</div>`;
    listEl.innerHTML = "";
    downloadBtn.href = "#";
    downloadBtn.classList.add("hidden");
    return;
  }

  const periodOptions = rows.map((row) => ({ value: String(row.month || ""), label: row.period_label }));
  const hasSelectedMonth = periodOptions.some((option) => option.value === String(state.selectedDownloadMonth || ""));
  if (!hasSelectedMonth) {
    state.selectedDownloadMonth = periodOptions.find((option) => option.value === String(state.month || ""))?.value || periodOptions[0]?.value || "";
  }

  periodSelect.innerHTML = periodOptions.map((option) => `<option value="${option.value}">${option.label}</option>`).join("");
  periodSelect.value = String(state.selectedDownloadMonth || "");

  const selectedRow = rows.find((row) => String(row.month || "") === String(state.selectedDownloadMonth || "")) || rows[0];
  if (selectedRow) {
    downloadBtn.href = selectedRow.download_url;
    downloadBtn.classList.remove("hidden");
  } else {
    downloadBtn.href = "#";
    downloadBtn.classList.add("hidden");
  }

  summaryEl.innerHTML = selectedRow ? [
    statusCard("Bưu cục", currentOfficeName(), "Tạo 1 file Excel gộp toàn bộ công đoạn có dữ liệu của bưu cục.", true),
    statusCard("Kỳ báo cáo", selectedRow.period_label || "-", selectedRow.count_note || "Báo cáo tổng hợp công đoạn"),
    statusCard("Số công đoạn", fmtNumber(selectedRow.count || 0), "Nhấn nút tải để tải file tổng hợp về máy."),
  ].join("") : `<div class="empty-state">Không có file tổng hợp cho bưu cục và tháng đang chọn.</div>`;

  listEl.innerHTML = rows.map((row) => `
    <article class="kpi ${String(row.month) === String(state.selectedDownloadMonth) ? "scope" : ""}">
      <div class="kpi-label">${row.period_label}</div>
      <div class="kpi-value">${fmtNumber(row.count || 0)}</div>
      <div class="kpi-note">${row.count_note || "Báo cáo tổng hợp công đoạn"}</div>
    </article>
  `).join("");
}

function renderSystemInfo() {
  const info = state.systemInfo || {};
  qs("systemInfo").innerHTML = [
    statusCard("Máy chủ", info.server || "-", "Nguồn dữ liệu của ứng dụng.", true),
    statusCard("Bưu cục", info.office_name || currentOfficeName(), `Mã POS: ${info.pos_code || "-"}`),
    statusCard("Database", info.database || "-", `Các tháng SQL: ${(info.months || []).join(", ") || "-"}`),
    statusCard("Cập nhật sản lượng", fmtDateTime(info.latest_item_relevant), `Cập nhật bất kỳ: ${fmtDateTime(info.latest_item_any)}`),
    statusCard("Cập nhật quá giang", fmtDateTime(info.latest_transit_relevant), `Cập nhật bất kỳ: ${fmtDateTime(info.latest_transit_any)}`),
    statusCard("File VCC2", fmtNumber(info.transport_file_count || 0), `Tháng hiện có: ${(info.transport_months || []).join(", ") || "-"} • ${info.transport_note || "-"}`),
    statusCard("File Thu gom", fmtNumber(info.collection_file_count || 0), `Tháng hiện có: ${(info.collection_months || []).join(", ") || "-"} • ${info.collection_note || "-"}`),
    statusCard("Ghi chú", info.source_note || "-", "Phân tách theo từng nguồn dữ liệu thực tế."),
  ].join("");

  const rows = state.dataStatus?.rows || [];
  const statusClass = (status) => {
    if (status === "OK") return "ok";
    if (status === "ERROR") return "error";
    return "warn";
  };
  qs("dataStatusTable").innerHTML = rows.length ? rows.map((row) => `
    <tr>
      <td>${row.office_name || row.office_code || "-"}</td>
      <td>${row.process_name || "-"}</td>
      <td>${row.source_type || "-"}</td>
      <td>${(row.available_months || []).join(", ") || "-"}</td>
      <td>${row.latest_month || "-"}</td>
      <td>${row.row_count == null ? "-" : fmtNumber(row.row_count)}</td>
      <td><span class="status-pill ${statusClass(row.status)}">${row.status || "WARN"}</span></td>
      <td>${row.message || "-"}</td>
      </tr>
    `).join("") : `<tr><td colspan="8" class="empty-state">Chưa có trạng thái dữ liệu để hiển thị.</td></tr>`;

  const health = state.operationsHealth || {};
  const healthStatusClass = (status) => {
    if (status === "OK" || status === "SUCCESS" || status === "available") return "ok";
    if (status === "FAILED" || status === "ERROR") return "error";
    return "warn";
  };
  const summaryCards = [
    ["Tong the", health.status || "Khong xac dinh", `Kiem tra: ${fmtDateTime(health.checked_at)}`],
    ["Warehouse", health.warehouse?.status || "Khong xac dinh", `Ready: ${health.warehouse?.ready ? "Co" : "Khong"}`],
    ["Rebuild moi nhat", health.latest_rebuild?.status || "Khong xac dinh", `ExitCode: ${health.latest_rebuild?.exit_code || "-"}`],
    ["Backup moi nhat", health.latest_backup?.status || "Khong xac dinh", `ExitCode: ${health.latest_backup?.exit_code || "-"}`],
  ];
  qs("operationsHealthSummary").innerHTML = summaryCards.map(([title, value, hint]) => `
    <article class="status-card">
      <div class="label">${title}</div>
      <div class="value"><span class="status-pill ${healthStatusClass(value)}">${value}</span></div>
      <div class="note">${hint}</div>
    </article>
  `).join("");

  const taskRows = health.tasks || [];
  qs("operationsHealthTasksTable").innerHTML = taskRows.length ? taskRows.map((task) => `
    <tr>
      <td>${task.name || "-"}</td>
      <td><span class="status-pill ${healthStatusClass(task.state)}">${task.state || "Khong xac dinh"}</span></td>
      <td>${fmtDateTime(task.last_run_time)}</td>
      <td>${task.last_task_result == null ? "-" : task.last_task_result}</td>
      <td>${fmtDateTime(task.next_run_time)}</td>
    </tr>
  `).join("") : `<tr><td colspan="5" class="empty-state">Khong doc duoc Scheduled Task.</td></tr>`;

  const warehouseTables = health.warehouse?.tables || [];
  qs("operationsHealthWarehouseTable").innerHTML = warehouseTables.length ? warehouseTables.map((row) => `
    <tr>
      <td>${row.table || "-"}</td>
      <td>${row.row_count == null ? "-" : fmtNumber(row.row_count)}</td>
    </tr>
  `).join("") : `<tr><td colspan="2" class="empty-state">Khong co so lieu row_count warehouse.</td></tr>`;

  const warnings = health.warnings || [];
  const errors = health.errors || [];
  qs("operationsHealthWarnings").innerHTML = warnings.length
    ? `<div class="message-box warn">${warnings.map((item) => `<div>${item}</div>`).join("")}</div>`
    : `<div class="empty-state">Khong co canh bao van hanh.</div>`;
  qs("operationsHealthErrors").innerHTML = errors.length
    ? `<div class="message-box error">${errors.map((item) => `<div>${item}</div>`).join("")}</div>`
    : `<div class="empty-state">Khong co loi van hanh.</div>`;
}

function syncDefaultOfficeOptions(allowed = [], selected = "") {
  qs("adminDefaultOffice").innerHTML = allowed.map((code) => {
    const office = (state.userAdmin?.offices || []).find((item) => item.code === code);
    return `<option value="${code}">${office?.name || code}</option>`;
  }).join("");
  qs("adminDefaultOffice").value = selected && allowed.includes(selected) ? selected : (allowed[0] || "");
}

function getSelectedAdminOffices() {
  return Array.from(qs("adminOfficeOptions").querySelectorAll("input[type='checkbox']:checked")).map((input) => input.value);
}

function renderAdmin() {
  if (!state.auth?.is_admin) {
    return;
  }

  const users = state.userAdmin?.users || [];
  const offices = state.userAdmin?.offices || [];

  qs("adminUsers").innerHTML = users.map((user) => `
    <article class="admin-user-card ${user.username === state.selectedManagedUser ? "active" : ""}" data-username="${user.username}">
      <strong>${user.username}</strong>
      <div class="muted">Bưu cục: ${user.allowed_offices.map((code) => offices.find((item) => item.code === code)?.name || code).join(", ")}</div>
      <div class="muted">Mặc định: ${offices.find((item) => item.code === user.default_office)?.name || user.default_office}</div>
      <div class="muted">${user.is_admin ? "Tài khoản quản trị" : "Tài khoản bưu cục"}</div>
    </article>
  `).join("") || `<div class="empty-state">Chưa có user.</div>`;

  document.querySelectorAll(".admin-user-card").forEach((card) => {
    card.addEventListener("click", () => {
      const username = card.dataset.username;
      const user = users.find((item) => item.username === username);
      if (!user) return;

      state.selectedManagedUser = username;
      qs("adminMode").value = "edit";
      qs("adminOriginalUsername").value = user.username;
      qs("adminUsername").value = user.username;
      qs("adminUsername").disabled = true;
      qs("adminPassword").value = "";
      qs("adminOfficeOptions").innerHTML = offices.map((office) => `
        <label class="checkbox-item">
          <input type="checkbox" value="${office.code}" ${user.allowed_offices.includes(office.code) ? "checked" : ""} ${user.is_admin ? "disabled" : ""}>
          <span>${office.name}</span>
        </label>
      `).join("");
      syncDefaultOfficeOptions(user.allowed_offices, user.default_office);
      qs("adminDeleteBtn").disabled = Boolean(user.is_admin);
      renderAdmin();
    });
  });

  if (!state.selectedManagedUser && qs("adminMode").value !== "edit") {
    qs("adminOfficeOptions").innerHTML = offices.map((office) => `
      <label class="checkbox-item">
        <input type="checkbox" value="${office.code}">
        <span>${office.name}</span>
      </label>
    `).join("");
    syncDefaultOfficeOptions([], "");
    qs("adminDeleteBtn").disabled = true;
  }
}

function resetAdminForm() {
  state.selectedManagedUser = "";
  qs("adminMode").value = "create";
  qs("adminOriginalUsername").value = "";
  qs("adminUsername").value = "";
  qs("adminUsername").disabled = false;
  qs("adminPassword").value = "";
  qs("adminMessage").textContent = "";
  renderAdmin();
}

function renderAll() {
  renderFilterStatus();
  renderOfficeCapabilities();
  renderNavAvailability();
  renderOverview();
  renderProduction();
  renderTransit();
  renderTransport();
  renderCollectionEnhanced();
  renderDelivery();
  renderLabor();
  renderAttendance530100();
  renderToday();
  renderWages();
  renderDownloads();
  renderSystemInfo();
  renderAdmin();
  renderModuleVisibility();
  saveUiPrefs();
}

async function refreshOffice() {
  setLoading(true, "Đang đồng bộ bộ lọc và nguồn dữ liệu...");
  try {
    const officeQuery = buildQuery({ office: state.office, module: state.activeModule });
    state.filters = await api.filters(officeQuery);
    if (PROCESS_MODULES.includes(state.activeModule) && !canOpenModuleWithoutCapability(state.activeModule) && !officeSupportsModule(state.activeModule)) {
      state.activeModule = "overview";
    }
    if (!state.month || !(state.filters.months || []).map(String).includes(String(state.month))) {
      state.month = String(state.filters.preferred_month || state.filters.months?.[0] || "");
    }
    if (!moduleUsesDayShift()) {
      state.day = "";
      state.shift = "";
    }
    renderFilters();
    await refreshData();
  } finally {
    setLoading(false);
  }
}

async function refreshData() {
  setLoading(true, "Đang tải dữ liệu dashboard...");
  try {
    const officeOnly = buildQuery({ office: state.office });
    const monthQuery = buildQuery({ office: state.office, month: state.month });
    const detailQuery = buildQuery({ office: state.office, month: state.month, day: state.day, shift: state.shift });
    const wagesQuery = buildQuery({
      office: state.office,
      month: state.month,
      day: state.day,
      shift: state.shift,
      employee_key: state.selectedPayrollEmployee,
    });
    const active = state.activeModule;
    const adminPromise = state.auth?.is_admin && active === "userAdmin" ? api.users() : Promise.resolve(state.userAdmin);

    const officeMeta = currentOfficeMeta();
    const hasSql = Boolean(officeMeta?.sql_code);
    const supportsTransport = Boolean(officeMeta?.processes?.transport);
    const supportsCollection = Boolean(officeMeta?.processes?.collection);
    const supportsDelivery = Boolean(officeMeta?.processes?.delivery);
    const needsOverview = active === "overview";
    const needsProduction = active === "production";
    const needsTransit = active === "transit";
    const needsToday = active === "today";
    const needsTransport = active === "transport";
    const needsCollection = active === "collection";
      const needsDelivery = active === "delivery";
      const needsLabor = active === "labor";
      const needsAttendance = active === "attendance";
      const needsWages = active === "wages";
      const needsDownloads = active === "downloads";

    [
      state.overview,
      state.daily,
      state.summary,
      state.mix,
      state.routes,
      state.monthlyComparison,
      state.today,
      state.transport,
      state.collection,
      state.delivery,
        state.labor,
        state.attendance530100Labor,
        state.attendance530100,
        state.attendance530100Status,
        state.wages,
        state.downloads,
        state.systemInfo,
        state.dataStatus,
        state.operationsHealth,
        state.userAdmin,
      ] = await Promise.all([
      hasSql && needsOverview ? api.overview(monthQuery) : Promise.resolve(state.overview || emptyOverviewPayload()),
      hasSql && (needsProduction || needsTransit) ? api.daily(monthQuery) : Promise.resolve(state.daily || []),
      hasSql && (needsProduction || needsTransit) ? api.summary(detailQuery) : Promise.resolve(state.summary || emptySummaryPayload()),
      hasSql && (needsProduction || needsTransit) ? api.mix(detailQuery) : Promise.resolve(state.mix || emptyMixPayload()),
      hasSql && (needsProduction || needsTransit) ? api.routes(detailQuery) : Promise.resolve(state.routes || []),
      hasSql && needsOverview ? api.monthlyComparison(officeOnly) : Promise.resolve(state.monthlyComparison || []),
      hasSql && needsToday ? api.today(officeOnly) : Promise.resolve(state.today || emptyTodayPayload()),
      needsTransport ? api.transport(monthQuery) : Promise.resolve(state.transport || emptyTransportPayload()),
        needsCollection ? api.collection(monthQuery) : Promise.resolve(state.collection || emptyCollectionPayload()),
        needsDelivery ? api.delivery(monthQuery) : Promise.resolve(state.delivery || emptyDeliveryPayload()),
        (needsLabor || needsWages) ? api.laborDirectory(officeOnly) : Promise.resolve(state.labor || { rows: [], count: 0 }),
        needsAttendance ? api.attendance530100Labor() : Promise.resolve(state.attendance530100Labor || { rows: [], count: 0 }),
        needsAttendance ? api.attendance530100(buildQuery({ year: state.attendance530100Year, month: state.attendance530100Month })) : Promise.resolve(state.attendance530100 || { rows: [], warnings: [] }),
        needsAttendance ? api.attendance530100Status(buildQuery({ month: currentAttendance530100MonthKey() })) : Promise.resolve(state.attendance530100Status || null),
        needsWages ? api.wages(wagesQuery) : Promise.resolve(state.wages),
        needsDownloads ? api.downloads(officeOnly) : Promise.resolve(state.downloads || []),
        api.systemInfo(officeOnly),
        active === "data" ? api.dataStatus() : Promise.resolve(state.dataStatus || { rows: [] }),
        active === "data" ? api.operationsHealth() : Promise.resolve(state.operationsHealth || {}),
        adminPromise,
      ]);

      if (needsAttendance) {
        state.attendance530100 = { ...(state.attendance530100 || {}), ...(state.attendance530100Status || {}) };
        state.attendance530100DraftRows = [...(state.attendance530100?.rows || [])];
        normalizeAttendance530100DraftRows();
      }

      renderAll();
  } finally {
    setLoading(false);
  }
}

async function initAuthenticated() {
  setLoading(true, "Đang khởi tạo phiên làm việc...");
  const session = await api.session();
  state.auth = session;
  restoreUiPrefs(session);
  qs("sessionBadge").textContent = `Đang đăng nhập: ${session.username}`;
  hideLogin();
  await refreshOffice();
}

async function runGuarded(task, inlineTarget) {
  try {
    await task();
  } catch (error) {
    setLoading(false);
    if (error.code === 401) {
      showLogin("Đăng nhập để vào dashboard.");
      return;
    }

    if (inlineTarget) {
      if (inlineTarget === "loginMessage" && !qs("loginOverlay").classList.contains("active")) {
        showLogin("");
      }
      qs(inlineTarget).textContent = error.message;
      showToast(error.message || "Đã xảy ra lỗi khi xử lý yêu cầu.");
      return;
    }

    showToast(error.message || "Đã xảy ra lỗi khi tải dữ liệu.");
    console.error(error);
  }
}

async function activateModule(module, office = state.office) {
  state.activeModule = module;
  state.office = office;
  state.day = "";
  state.shift = "";
  await refreshOffice();
}

async function runAttendanceGuarded(task) {
  state.attendance530100UiError = "";
  try {
    await task();
  } catch (error) {
    const message = error?.message || "Đã xảy ra lỗi ở module chấm công 530100.";
    state.attendance530100UiError = message;
    renderAttendance530100();
    showToast(message);
    if (error?.code === 401) {
      showLogin("Đăng nhập để tiếp tục thao tác chấm công.");
      return;
    }
    console.error(error);
  }
}

function bindEvents() {
  qs("loginForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    await runGuarded(async () => {
      await api.login(qs("loginUser").value.trim(), qs("loginPassword").value);
      await initAuthenticated();
    }, "loginMessage");
  });

  qs("logoutBtn").addEventListener("click", async () => {
    await runGuarded(async () => {
      await api.logout();
      state.auth = null;
      state.selectedPayrollEmployee = "";
      qs("sessionBadge").textContent = "Chưa đăng nhập";
      showLogin("Hãy đăng nhập lại để tiếp tục.");
    });
  });

  document.querySelectorAll(".module-tab").forEach((button) => {
    button.addEventListener("click", async () => {
      await runGuarded(() => activateModule(button.dataset.module));
    });
  });

  document.querySelectorAll(".process-tab, .process-subtab").forEach((button) => {
    button.addEventListener("click", async () => {
      await runGuarded(() => activateModule(button.dataset.module));
    });
  });

  qs("headerActionDownload").addEventListener("click", async () => {
    await runGuarded(() => activateModule("downloads"));
    window.scrollTo({ top: 0, behavior: "smooth" });
  });

    qs("headerActionData").addEventListener("click", async () => {
      await runGuarded(() => activateModule("data"));
      window.scrollTo({ top: 0, behavior: "smooth" });
    });

    qs("attendanceYearFilter").addEventListener("change", async (event) => {
      state.attendance530100Year = event.target.value;
      clearAttendance530100Preview();
      await runAttendanceGuarded(refreshData);
    });

    qs("attendanceMonthFilter").addEventListener("change", async (event) => {
      state.attendance530100Month = event.target.value;
      clearAttendance530100Preview();
      await runAttendanceGuarded(refreshData);
    });

    qs("attendanceReloadBtn").addEventListener("click", async () => {
      clearAttendance530100Preview();
      await runAttendanceGuarded(refreshData);
    });

    qs("attendanceTemplateBtn").addEventListener("click", async () => {
      await runAttendanceGuarded(async () => {
        const payload = await api.attendance530100Template(buildQuery({ year: state.attendance530100Year, month: state.attendance530100Month }));
        state.attendance530100DraftRows = payload.rows || [];
        clearAttendance530100Preview();
        normalizeAttendance530100DraftRows();
        renderAttendance530100();
      });
    });

    qs("attendanceHistoryBtn").addEventListener("click", async () => {
      await runAttendanceGuarded(async () => {
        const payload = await api.attendance530100History(buildQuery({ month: currentAttendance530100MonthKey() }));
        state.attendance530100History = payload.rows || [];
        renderAttendance530100();
      });
    });

    qs("attendanceLockBtn").addEventListener("click", async () => {
      await runAttendanceGuarded(async () => {
        if (!window.confirm(`Khóa tháng ${currentAttendance530100MonthKey()}? Sau khi khóa sẽ không lưu/chỉnh sửa được.`)) return;
        const payload = await api.lockAttendance530100({ month: currentAttendance530100MonthKey() });
        state.attendance530100Status = payload;
        clearAttendance530100Preview();
        await refreshData();
        showToast("Đã khóa tháng chấm công.", "success");
      });
    });

    qs("attendanceUnlockBtn").addEventListener("click", async () => {
      await runAttendanceGuarded(async () => {
        const reason = window.prompt(`Nhập lý do mở khóa tháng ${currentAttendance530100MonthKey()}:`, "");
        if (reason == null) return;
        if (!String(reason).trim()) {
          throw new Error("Phải nhập lý do mở khóa.");
        }
        const payload = await api.unlockAttendance530100({ month: currentAttendance530100MonthKey(), reason });
        state.attendance530100Status = payload;
        clearAttendance530100Preview();
        await refreshData();
        showToast("Đã mở khóa tháng chấm công.", "success");
      });
    });

    qs("attendanceAddRowBtn").addEventListener("click", () => {
      if ((state.attendance530100Status?.status || state.attendance530100?.status) === "LOCKED") {
        showToast("Tháng đang LOCKED, không thể thêm dòng.");
        return;
      }
      const month = String(state.attendance530100Month).padStart(2, "0");
      state.attendance530100DraftRows.push({
        date: `${state.attendance530100Year}-${month}-01`,
        office_code: "530100",
        office_name: "KTC1 Huế 1",
        shift_code: "CA1",
        shift_name: "Ca 1",
        shift_time: "05h00-13h00",
        employee_key: "",
        employee_code: "",
        employee_name: "",
        role: "KTV",
        role_label: "Khai thác viên",
        shift_leader_name: "",
        quality_coefficient: 1.0,
        note: "",
      });
      clearAttendance530100Preview();
      normalizeAttendance530100DraftRows();
      renderAttendance530100();
    });

    qs("attendanceSaveBtn").addEventListener("click", async () => {
      await runAttendanceGuarded(async () => {
        if ((state.attendance530100Status?.status || state.attendance530100?.status) === "LOCKED") {
          throw new Error("Tháng chấm công đang LOCKED, không thể lưu.");
        }
        normalizeAttendance530100DraftRows();
        if ((state.attendance530100DraftRows || []).some((row) => row.valid_status === "ERROR")) {
          throw new Error("Bảng chấm công còn dòng chưa hợp lệ, chưa thể lưu.");
        }
        const payload = await api.saveAttendance530100({
          office_code: "530100",
          year: Number(state.attendance530100Year),
          month: currentAttendance530100MonthKey(),
          rows: state.attendance530100DraftRows,
        });
        clearAttendance530100Preview();
        state.attendance530100 = payload;
        state.attendance530100Status = payload;
        state.attendance530100DraftRows = [...(payload.rows || [])];
        normalizeAttendance530100DraftRows();
        renderAttendance530100();
        showToast("Đã lưu bảng chấm công 530100.", "success");
      });
    });

    qs("attendancePreviewBtn").addEventListener("click", async () => {
      state.attendance530100PreviewError = "";
      try {
        const payload = await api.attendance530100WagePreview(buildQuery({
          month: currentAttendance530100MonthKey(),
          allocation_method: state.attendance530100AllocationMethod || "A1_COEFFICIENT_WEIGHTED",
        }));
        state.attendance530100Preview = payload;
        state.attendance530100PreviewError = "";
        renderAttendance530100();
        showToast("Đã tải preview lương từ chấm công 530100.", "success");
      } catch (error) {
        const message = error?.message || "Đã xảy ra lỗi khi tải preview lương.";
        state.attendance530100PreviewError = message;
        state.attendance530100UiError = message;
        renderAttendance530100();
        showToast(message);
        if (error?.code === 401) {
          showLogin("Đăng nhập để tiếp tục xem preview lương.");
          return;
        }
        console.error(error);
      }
    });

    qs("attendanceComparisonBtn")?.addEventListener("click", async () => {
      state.attendance530100ComparisonError = "";
      try {
        const payload = await api.attendance530100AllocationComparison(buildQuery({
          month: currentAttendance530100MonthKey(),
        }));
        state.attendance530100Comparison = payload;
        state.attendance530100ComparisonError = "";
        renderAttendance530100();
        showToast("Đã tải so sánh A1/A2 cho chấm công 530100.", "success");
      } catch (error) {
        const message = error?.message || "Đã xảy ra lỗi khi tải so sánh A1/A2.";
        state.attendance530100ComparisonError = message;
        state.attendance530100UiError = message;
        renderAttendance530100();
        showToast(message);
        if (error?.code === 401) {
          showLogin("Đăng nhập để tiếp tục xem so sánh A1/A2.");
          return;
        }
        console.error(error);
      }
    });

    qs("attendanceAllocationMethod")?.addEventListener("change", async (event) => {
      state.attendance530100AllocationMethod = event.target.value || "A1_COEFFICIENT_WEIGHTED";
      if (!state.attendance530100Preview) {
        renderAttendance530100();
        return;
      }
      state.attendance530100PreviewError = "";
      try {
        const payload = await api.attendance530100WagePreview(buildQuery({
          month: currentAttendance530100MonthKey(),
          allocation_method: state.attendance530100AllocationMethod,
        }));
        state.attendance530100Preview = payload;
        renderAttendance530100();
      } catch (error) {
        const message = error?.message || "Khong tai duoc preview phan bo luong.";
        state.attendance530100PreviewError = message;
        renderAttendance530100();
        console.error(error);
      }
    });

  qs("resetFiltersBtn").addEventListener("click", async () => {
    state.month = String(state.filters?.preferred_month || state.filters?.months?.[0] || "");
    state.day = "";
    state.shift = "";
    renderFilters();
    await runGuarded(refreshData);
  });

  qs("officeFilter").addEventListener("change", async (event) => {
    state.office = event.target.value;
    state.selectedPayrollEmployee = "";
    await runGuarded(refreshOffice);
  });

  qs("downloadOfficeFilter").addEventListener("change", async (event) => {
    state.office = event.target.value;
    state.selectedPayrollEmployee = "";
    await runGuarded(refreshOffice);
  });

  qs("monthFilter").addEventListener("change", async (event) => {
    state.month = event.target.value;
    state.day = "";
    state.selectedPayrollEmployee = "";
    renderFilters();
    await runGuarded(refreshData);
  });

  qs("downloadPeriodFilter").addEventListener("change", (event) => {
    state.selectedDownloadMonth = event.target.value;
    renderDownloads();
  });

  qs("dayFilter").addEventListener("change", async (event) => {
    state.day = event.target.value;
    await runGuarded(refreshData);
  });

  qs("shiftFilter").addEventListener("change", async (event) => {
    state.shift = event.target.value;
    await runGuarded(refreshData);
  });

  qs("wageEmployeeSelect").addEventListener("change", async (event) => {
    state.selectedPayrollEmployee = event.target.value;
    await runGuarded(refreshData);
  });

  qs("adminOfficeOptions").addEventListener("change", () => {
    const allowed = getSelectedAdminOffices();
    const current = qs("adminDefaultOffice").value;
    syncDefaultOfficeOptions(allowed, current);
  });

  qs("adminResetBtn").addEventListener("click", () => {
    resetAdminForm();
  });

  qs("adminDeleteBtn").addEventListener("click", async () => {
    const username = qs("adminOriginalUsername").value;
    if (!username) {
      qs("adminMessage").textContent = "Chọn user cần xóa.";
      return;
    }

    await runGuarded(async () => {
      await api.deleteUser(username);
      qs("adminMessage").textContent = `Đã xóa user ${username}.`;
      resetAdminForm();
      state.userAdmin = await api.users();
      renderAdmin();
    }, "adminMessage");
  });

  qs("userAdminForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    const mode = qs("adminMode").value;
    const username = qs("adminUsername").value.trim();
    const password = qs("adminPassword").value;
    const allowed_offices = getSelectedAdminOffices();
    const default_office = qs("adminDefaultOffice").value;
    const payload = { username, password, allowed_offices, default_office };

    await runGuarded(async () => {
      if (mode === "edit") {
        await api.updateUser(qs("adminOriginalUsername").value, payload);
        qs("adminMessage").textContent = `Đã cập nhật user ${qs("adminOriginalUsername").value}.`;
      } else {
        await api.createUser(payload);
        qs("adminMessage").textContent = `Đã tạo user ${username}.`;
      }
      state.userAdmin = await api.users();
      resetAdminForm();
      renderAdmin();
    }, "adminMessage");
  });
}

async function boot() {
  bindEvents();
  renderPageHeader();
  renderModuleVisibility();
  await runGuarded(initAuthenticated);
}

boot();


