import { qs } from "./utils.js";

export function showLogin(message = "") {
  qs("loginOverlay").classList.add("active");
  qs("loginMessage").textContent = message;
}

export function hideLogin() {
  qs("loginOverlay").classList.remove("active");
  qs("loginMessage").textContent = "";
}

export function renderModuleVisibility(activeModule) {
  document.querySelectorAll(".module-panel").forEach((panel) => {
    panel.classList.toggle("hidden", panel.dataset.module !== activeModule);
  });
  document.querySelectorAll(".module-tab").forEach((tab) => {
    tab.classList.toggle("active", tab.dataset.module === activeModule);
  });
}
