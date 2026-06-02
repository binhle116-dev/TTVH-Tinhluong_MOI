import { fmtNumber, qs } from "../utils.js";

export function renderDownloads(files) {
  qs("monthlyItemDownloads").innerHTML = files.length
    ? files.map((file) => `
      <article class="download-card">
        <div class="download-card-head">
          <strong>${file.period_label}</strong>
          <span>Excel</span>
        </div>
        <div class="download-title">${file.label}</div>
        <div class="muted">${file.filename}</div>
        <div class="muted">${fmtNumber(file.size)} bytes</div>
        <div class="download-actions">
          <a class="button primary" href="${file.download_url}" download>T\u1ea3i file th\u00e1ng ${String(file.month).padStart(2, "0")}</a>
        </div>
      </article>
    `).join("")
    : `<div class="empty-state">Ch\u01b0a c\u00f3 file s\u1ea3n l\u01b0\u1ee3ng theo th\u00e1ng \u0111\u1ec3 t\u1ea3i.</div>`;
}
