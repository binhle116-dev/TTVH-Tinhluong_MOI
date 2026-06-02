import { fmtNumber, qs } from "../utils.js";

export function renderData(files) {
  qs("fileInventory").innerHTML = files.map((file) => `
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
