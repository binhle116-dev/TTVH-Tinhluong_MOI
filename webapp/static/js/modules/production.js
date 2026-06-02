import { fmtNumber, qs } from "../utils.js";

export function renderProduction(state) {
  renderProductionStatus(state.summary, state.mix);
  renderMonthlyComparison(state.monthlyComparison, state.month);
  renderDailyBars(state.daily, state.day, state.shift);
  renderMetricList("itemMix", state.mix?.item_mix || [], "Loai", "SoLuong");
}

function renderProductionStatus(summary, mix) {
  const topItem = summary?.top_item_type
    ? `${summary.top_item_type.label} (${fmtNumber(summary.top_item_type.value)})`
    : "Kh\u00f4ng c\u00f3 d\u1eef li\u1ec7u";
  const distinctTypes = mix?.item_mix?.length || 0;

  qs("productionStatus").innerHTML = [
    {
      label: "Ph\u1ea1m vi \u0111ang xem",
      value: summary?.scope_label || "Th\u00e1ng 03/2026 / T\u1ea5t c\u1ea3 ca",
      note: `Ca \u0111ang ch\u1ecdn: ${summary?.scope_shift_label || "T\u1ea5t c\u1ea3 ca"}`,
      scope: true,
    },
    {
      label: "T\u1ed5ng s\u1ea3n l\u01b0\u1ee3ng",
      value: fmtNumber(summary?.item_total || 0),
      note: "T\u1ed5ng b\u01b0u g\u1eedi trong b\u1ed9 l\u1ecdc hi\u1ec7n t\u1ea1i.",
    },
    {
      label: "Lo\u1ea1i n\u1ed5i b\u1eadt",
      value: topItem,
      note: `C\u00f3 ${fmtNumber(distinctTypes)} lo\u1ea1i \u0111ang hi\u1ec3n th\u1ecb trong c\u01a1 c\u1ea5u.`,
    },
    {
      label: "Tr\u1ea1ng th\u00e1i l\u1ecdc",
      value: summary?.scope_day ? "\u0110\u00e3 thu h\u1eb9p theo ng\u00e0y" : "\u0110ang xem to\u00e0n th\u00e1ng",
      note: summary?.scope_shift ? `Chi ti\u1ebft cho ${summary.scope_shift}.` : "\u0110ang t\u1ed5ng h\u1ee3p ca 1, ca 2, ca 3.",
    },
  ].map(renderStatusCard).join("");
}

function renderMonthlyComparison(rows, selectedMonth) {
  const maxItem = Math.max(...rows.map((row) => Number(row.item_total || 0)), 1);
  qs("monthlyCompare").innerHTML = rows.length ? rows.map((row) => {
    const active = String(row.Thang) === String(selectedMonth);
    const itemWidth = (Number(row.item_total || 0) / maxItem) * 100;
    const transitWidth = (Number(row.transit_bags || 0) / maxItem) * 100;
    const itemChange = Number(row.item_change_pct || 0);
    const transitChange = Number(row.transit_change_pct || 0);
    return `
      <article class="month-card ${active ? "active" : ""}">
        <div class="month-card-head">
          <strong>Tháng ${String(row.Thang).padStart(2, "0")}/2026</strong>
          <span>${active ? "Đang xem" : "So sánh"}</span>
        </div>
        <div class="month-metric">
          <span>Sản lượng</span>
          <strong>${fmtNumber(row.item_total)}</strong>
          <em>${itemChange >= 0 ? "+" : ""}${itemChange}% so với tháng trước</em>
        </div>
        <div class="metric-bar"><div class="metric-bar-fill" style="width:${itemWidth}%"></div></div>
        <div class="month-metric">
          <span>Túi quá giang</span>
          <strong>${fmtNumber(row.transit_bags)}</strong>
          <em>${transitChange >= 0 ? "+" : ""}${transitChange}% so với tháng trước</em>
        </div>
        <div class="metric-bar transit-bar"><div class="metric-bar-fill transit-fill" style="width:${transitWidth}%"></div></div>
      </article>
    `;
  }).join("") : `<div class="empty-state">Chưa có dữ liệu so sánh giữa các tháng.</div>`;
}

function renderDailyBars(rows, selectedDay, selectedShift) {
  const filteredRows = selectedDay ? rows.filter((row) => String(row.day) === String(selectedDay)) : rows;
  const shifts = selectedShift ? [selectedShift] : ["CA1", "CA2", "CA3"];
  const maxItem = Math.max(...filteredRows.map((r) => Math.max(...shifts.map((shift) => r[`${shift}_item`] || 0))), 1);
  const maxTransit = Math.max(...filteredRows.map((r) => Math.max(...shifts.map((shift) => r[`${shift}_transit_bags`] || 0))), 1);

  qs("dailyBars").innerHTML = filteredRows.length ? filteredRows.map((row) => `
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
  `).join("") : `<div class="empty-state">Kh\u00f4ng c\u00f3 d\u1eef li\u1ec7u s\u1ea3n l\u01b0\u1ee3ng cho b\u1ed9 l\u1ecdc hi\u1ec7n t\u1ea1i.</div>`;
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
  `).join("") : `<div class="empty-state">Kh\u00f4ng c\u00f3 d\u1eef li\u1ec7u cho b\u1ed9 l\u1ecdc hi\u1ec7n t\u1ea1i.</div>`;
}

function renderStatusCard(card) {
  return `
    <article class="kpi ${card.scope ? "scope" : ""}">
      <div class="kpi-label">${card.label}</div>
      <div class="kpi-value">${card.value}</div>
      <div class="kpi-note">${card.note}</div>
    </article>
  `;
}
