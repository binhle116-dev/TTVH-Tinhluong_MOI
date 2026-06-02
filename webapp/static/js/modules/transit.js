import { fmtNumber, qs } from "../utils.js";

export function renderTransit(state) {
  renderTransitStatus(state.summary);
  renderTransitMix(state.mix?.transit_mix || []);
  renderRoutes(state.routes || []);
}

function renderTransitStatus(summary) {
  const topTransit = summary?.top_transit_service
    ? `${summary.top_transit_service.label} (${fmtNumber(summary.top_transit_service.value)} t\u00fai)`
    : "Kh\u00f4ng c\u00f3 d\u1eef li\u1ec7u";

  qs("transitStatus").innerHTML = [
    {
      label: "Ph\u1ea1m vi \u0111ang xem",
      value: summary?.scope_label || "To\u00e0n th\u00e1ng / T\u1ea5t c\u1ea3 ca",
      note: "S\u1ed1 li\u1ec7u n\u00e0y \u00e1p d\u1ee5ng cho to\u00e0n b\u1ed9 b\u1ea3ng tuy\u1ebfn v\u00e0 c\u01a1 c\u1ea5u qu\u00e1 giang.",
      scope: true,
    },
    {
      label: "T\u1ed5ng t\u00fai qu\u00e1 giang",
      value: fmtNumber(summary?.transit_bags || 0),
      note: "T\u1ed5ng s\u1ed1 t\u00fai qu\u00e1 giang theo b\u1ed9 l\u1ecdc hi\u1ec7n t\u1ea1i.",
    },
    {
      label: "T\u1ed5ng b\u01b0u g\u1eedi / kg",
      value: `${fmtNumber(summary?.transit_items || 0)} / ${fmtNumber(summary?.transit_weight || 0)}`,
      note: "S\u1ed1 b\u01b0u g\u1eedi v\u00e0 t\u1ed5ng kh\u1ed1i l\u01b0\u1ee3ng quy \u0111\u1ed5i kg.",
    },
    {
      label: "D\u1ecbch v\u1ee5 n\u1ed5i b\u1eadt",
      value: topTransit,
      note: summary?.scope_shift ? `\u0110ang xem ri\u00eang ${summary.scope_shift}.` : "\u0110ang t\u1ed5ng h\u1ee3p t\u1ea5t c\u1ea3 ca.",
    },
  ].map(renderStatusCard).join("");
}

function renderTransitMix(items) {
  const maxValue = Math.max(...items.map((x) => Number(x.SoTui || 0)), 1);
  qs("transitMix").innerHTML = items.length ? items.map((row) => `
    <div class="metric-row">
      <div class="metric-head">
        <strong>${row.ServiceCode}</strong>
        <span>${fmtNumber(row.SoTui)}</span>
      </div>
      <div class="metric-bar">
        <div class="metric-bar-fill" style="width:${(Number(row.SoTui) / maxValue) * 100}%"></div>
      </div>
    </div>
  `).join("") : `<div class="empty-state">Kh\u00f4ng c\u00f3 d\u1eef li\u1ec7u qu\u00e1 giang cho b\u1ed9 l\u1ecdc hi\u1ec7n t\u1ea1i.</div>`;
}

function renderRoutes(routes) {
  qs("routesTable").innerHTML = routes.length ? routes.map((row) => `
    <tr>
      <td>${row.Tuyen}</td>
      <td>${row.ServiceCode}</td>
      <td>${fmtNumber(row.SoTui)}</td>
      <td>${fmtNumber(row.TongSoLuongBuuGui)}</td>
      <td>${fmtNumber(row.TongKhoiLuongKg)}</td>
    </tr>
  `).join("") : `<tr><td colspan="5" class="empty-state">Kh\u00f4ng c\u00f3 d\u1eef li\u1ec7u tuy\u1ebfn cho b\u1ed9 l\u1ecdc hi\u1ec7n t\u1ea1i.</td></tr>`;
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
