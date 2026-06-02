export function qs(id) {
  const element = document.getElementById(id);
  if (element) return element;
  return {
    id,
    value: "",
    disabled: false,
    checked: false,
    files: [],
    dataset: {},
    style: {},
    classList: {
      add() {},
      remove() {},
      toggle() {},
      contains() { return false; },
    },
    set innerHTML(_value) {},
    get innerHTML() { return ""; },
    set textContent(_value) {},
    get textContent() { return ""; },
    set href(_value) {},
    get href() { return "#"; },
    addEventListener() {},
    appendChild() {},
    remove() {},
    scrollIntoView() {},
  };
}

export function fmtNumber(value) {
  return new Intl.NumberFormat("vi-VN").format(Number(value || 0));
}

export function fmtDateTime(value) {
  if (!value) return "Chưa có";
  return value.replace("T", " ");
}

export function buildQuery(params = {}) {
  const query = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== "") {
      query.set(key, value);
    }
  });
  return query.toString() ? `?${query.toString()}` : "";
}
