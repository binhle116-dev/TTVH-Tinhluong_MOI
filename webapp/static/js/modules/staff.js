import { fmtNumber, qs } from "../utils.js";

export function renderStaffModule(state) {
  renderStaffStatus(state.summary, state.staff);
  renderStaffFocusAndSchedule(state.staff, state.day);
}

function renderStaffStatus(summary, staff) {
  const recommended = summary?.recommended_support;
  const adviceCount = staff?.advice?.length || 0;

  qs("staffStatus").innerHTML = [
    {
      label: "Ph\u1ea1m vi \u0111ang xem",
      value: summary?.scope_label || "To\u00e0n th\u00e1ng / T\u1ea5t c\u1ea3 ca",
      note: summary?.scope_day ? "\u0110ang xem nh\u00e2n s\u1ef1 c\u1ee7a ng\u00e0y \u0111\u00e3 ch\u1ecdn." : "Ch\u1ecdn ng\u00e0y \u0111\u1ec3 xem nh\u00e2n s\u1ef1 chi ti\u1ebft v\u00e0 ng\u01b0\u1eddi ngh\u1ec9.",
      scope: true,
    },
    {
      label: "Ca \u01b0u ti\u00ean h\u1ed7 tr\u1ee3",
      value: recommended?.priority_shift || "Ch\u1ecdn ng\u00e0y",
      note: recommended?.note || "H\u1ec7 th\u1ed1ng ch\u1ec9 g\u1ee3i \u00fd h\u1ed7 tr\u1ee3 khi \u0111\u00e3 ch\u1ecdn ng\u00e0y c\u1ee5 th\u1ec3.",
    },
    {
      label: "Ng\u01b0\u1eddi ngh\u1ec9",
      value: recommended?.off || "Ch\u01b0a x\u00e1c \u0111\u1ecbnh",
      note: summary?.scope_day ? "L\u1ea5y t\u1eeb l\u1ecbch ph\u00e2n c\u00f4ng c\u1ee7a ng\u00e0y \u0111ang xem." : "C\u1ea7n ch\u1ecdn ng\u00e0y \u0111\u1ec3 hi\u1ec3n th\u1ecb ng\u01b0\u1eddi ngh\u1ec9.",
    },
    {
      label: "Khuy\u1ebfn ngh\u1ecb c\u00f3 s\u1eb5n",
      value: fmtNumber(adviceCount),
      note: "S\u1ed1 d\u00f2ng h\u01b0\u1edbng d\u1eabn/khuy\u1ebfn ngh\u1ecb \u0111ang c\u00f3 trong file nh\u00e2n s\u1ef1.",
    },
  ].map(renderStatusCard).join("");
}

function renderStaffFocusAndSchedule(staff, selectedDay) {
  const advice = staff?.advice || [];
  const schedule = staff?.schedule || [];

  qs("staffFocus").innerHTML = advice.slice(0, 4).map((row) => `
    <div class="focus-strip">
      <strong>${row.NoiDung}</strong>
      <div class="muted">${row.ChiTiet}</div>
    </div>
  `).join("");

  if (!schedule.length) {
    qs("staffSchedule").innerHTML = `<div class="empty-state">Ch\u1ecdn ng\u00e0y \u0111\u1ec3 xem l\u1ecbch nh\u00e2n s\u1ef1.</div>`;
    return;
  }

  if (!selectedDay) {
    qs("staffSchedule").innerHTML = schedule.slice(0, 3).map((day) => `
      <div class="focus-strip">
        <strong>${day.Ngay} / ${day.Thu}</strong>
        <div class="muted">H\u1ed7 tr\u1ee3 \u01b0u ti\u00ean: ${day.UuTienHoTro} / Ngh\u1ec9: ${day.Nghi}</div>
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
        ["H\u1ed7 tr\u1ee3", day.HoTro], ["Ngh\u1ec9", day.Nghi],
      ].map(([label, value]) => `
        <div class="slot">
          <div class="slot-title">${label}</div>
          <div class="slot-person">${value}</div>
        </div>
      `).join("")}
    </div>
  `;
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
