import { fmtNumber, qs } from "../utils.js";

export function renderOverview(overview, daily) {
  renderKpis(overview.kpis);
  renderTrendChart(daily);
  renderDonuts(overview.shift_cards);
  renderShiftAdviceCards(overview.shift_cards);
  renderPeaks(overview);
}

function renderKpis(kpis) {
  const cards = [
    ["T\u1ed5ng s\u1ea3n l\u01b0\u1ee3ng b\u01b0u g\u1eedi", fmtNumber(kpis.item_total)],
    ["T\u1ed5ng t\u00fai qu\u00e1 giang", fmtNumber(kpis.transit_bags)],
    ["T\u1ed5ng b\u01b0u g\u1eedi qu\u00e1 giang", fmtNumber(kpis.transit_items)],
    ["T\u1ed5ng kg qu\u00e1 giang", fmtNumber(kpis.transit_weight)],
    ["D\u00f2ng trace ph\u00f9 h\u1ee3p", fmtNumber(kpis.item_trace_rows)],
    ["Item-ng\u00e0y-ca kh\u00e1c nhau", fmtNumber(kpis.item_distinct_shift)],
  ];

  qs("kpiGrid").innerHTML = cards.map(([label, value]) => `
    <article class="kpi">
      <div class="kpi-label">${label}</div>
      <div class="kpi-value">${value}</div>
    </article>
  `).join("");
}

function renderTrendChart(rows) {
  const width = 860;
  const height = 280;
  const padding = { top: 20, right: 16, bottom: 34, left: 16 };
  const innerWidth = width - padding.left - padding.right;
  const innerHeight = height - padding.top - padding.bottom;
  const maxValue = Math.max(
    ...rows.map((row) => Math.max(row.item_total || 0, row.transit_bags_total || 0)),
    1,
  );

  const xPos = (index) => padding.left + (innerWidth * index) / Math.max(rows.length - 1, 1);
  const yPos = (value) => padding.top + innerHeight - (innerHeight * value) / maxValue;

  const itemPoints = rows.map((row, index) => `${xPos(index)},${yPos(row.item_total)}`).join(" ");
  const transitPoints = rows.map((row, index) => `${xPos(index)},${yPos(row.transit_bags_total)}`).join(" ");
  const itemArea = `${padding.left},${padding.top + innerHeight} ${itemPoints} ${padding.left + innerWidth},${padding.top + innerHeight}`;
  const transitArea = `${padding.left},${padding.top + innerHeight} ${transitPoints} ${padding.left + innerWidth},${padding.top + innerHeight}`;

  const labels = rows
    .filter((row) => row.day === rows[0]?.day || row.day % 5 === 0 || row.day === rows[rows.length - 1]?.day)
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
          <stop offset="0%" stop-color="rgba(32,117,214,0.30)" />
          <stop offset="100%" stop-color="rgba(32,117,214,0.02)" />
        </linearGradient>
        <linearGradient id="transitFill" x1="0" x2="0" y1="0" y2="1">
          <stop offset="0%" stop-color="rgba(19,163,143,0.26)" />
          <stop offset="100%" stop-color="rgba(19,163,143,0.02)" />
        </linearGradient>
      </defs>
      ${grid}
      <polygon points="${itemArea}" fill="url(#itemFill)"></polygon>
      <polygon points="${transitArea}" fill="url(#transitFill)"></polygon>
      <polyline points="${itemPoints}" fill="none" stroke="#2075d6" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"></polyline>
      <polyline points="${transitPoints}" fill="none" stroke="#13a38f" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"></polyline>
      ${labels}
    </svg>
    <div class="chart-caption">
      <span>B\u01b0u g\u1eedi v\u00e0 qu\u00e1 giang bi\u1ebfn \u0111\u1ed9ng theo ng\u00e0y trong th\u00e1ng 03/2026</span>
      <span>\u0110\u1ec9nh cao nh\u1ea5t: ${fmtNumber(maxValue)}</span>
    </div>
  `;
}

function renderDonuts(cards) {
  qs("shiftDonuts").innerHTML = cards.map((card) => {
    const itemColor = `conic-gradient(#2075d6 0deg ${card.item_share * 3.6}deg, rgba(33,47,39,0.08) ${card.item_share * 3.6}deg 360deg)`;
    return `
      <article class="donut-card">
        <div class="donut" style="background:${itemColor}">
          <div class="donut-value">${card.item_share}%</div>
        </div>
        <div>
          <div class="shift-code">${card.label}</div>
          <div class="shift-volume">${fmtNumber(card.item_volume)}</div>
          <div class="muted">B\u01b0u g\u1eedi trong th\u00e1ng</div>
          <div class="shift-card-line"><span>T\u00fai qu\u00e1 giang</span><strong>${fmtNumber(card.transit_bags)}</strong></div>
          <div class="shift-card-line"><span>T\u1ef7 tr\u1ecdng qu\u00e1 giang</span><strong>${card.transit_bag_share}%</strong></div>
          <div class="shift-card-line"><span>B\u01b0u g\u1eedi qu\u00e1 giang</span><strong>${fmtNumber(card.transit_items)}</strong></div>
        </div>
      </article>
    `;
  }).join("");
}

function renderShiftAdviceCards(cards) {
  qs("shiftCards").innerHTML = cards.map((card) => `
    <article class="shift-card">
      <div class="shift-code">${card.code}</div>
      <div class="shift-volume">${fmtNumber(card.item_volume)}</div>
      <div class="muted">${card.label}</div>
      <div class="shift-card-line"><span>\u01afu ti\u00ean nh\u00e2n s\u1ef1</span><strong>${card.item_share >= 40 ? "Cao" : card.item_share >= 25 ? "Trung b\u00ecnh" : "Th\u1ea5p"}</strong></div>
      <div class="shift-card-line"><span>T\u1ea3i b\u01b0u g\u1eedi</span><strong>${card.item_share}%</strong></div>
      <div class="shift-card-line"><span>T\u1ea3i qu\u00e1 giang</span><strong>${card.transit_bag_share}%</strong></div>
    </article>
  `).join("");
}

function renderPeaks(overview) {
  qs("itemPeaks").innerHTML = overview.top_item_days.map((row) => `
    <div class="peak-row">
      <div class="peak-head">
        <strong>Ng\u00e0y ${row.Ngay} / ${row.Ca}</strong>
        <span>${fmtNumber(row.SoLuong)}</span>
      </div>
    </div>
  `).join("");

  qs("transitPeaks").innerHTML = overview.top_transit_days.map((row) => `
    <div class="peak-row">
      <div class="peak-head">
        <strong>Ng\u00e0y ${row.Ngay} / ${row.Ca}</strong>
        <span>${fmtNumber(row.SoTui)} t\u00fai</span>
      </div>
    </div>
  `).join("");
}
