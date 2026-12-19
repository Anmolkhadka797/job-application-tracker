const STATUSES = ["wishlist", "applied", "phone_screen", "interview", "offer", "rejected", "withdrawn"];
const label = (s) => s.replace("_", " ").replace(/^\w/, (c) => c.toUpperCase());

const els = {
  rows: document.getElementById("rows"),
  empty: document.getElementById("empty"),
  stats: document.getElementById("stats"),
  form: document.getElementById("add-form"),
  formError: document.getElementById("form-error"),
  search: document.getElementById("search"),
  filter: document.getElementById("filter-status"),
  sort: document.getElementById("sort"),
  statusSelect: document.getElementById("status-select"),
};

function fillStatusOptions() {
  for (const s of STATUSES) {
    els.statusSelect.add(new Option(label(s), s, false, s === "applied"));
    els.filter.add(new Option(label(s), s));
  }
}

async function api(path, options = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (res.status === 204) return null;
  const body = await res.json();
  if (!res.ok) throw Object.assign(new Error(body.error || "Request failed"), { body });
  return body;
}

function cell(text) {
  const td = document.createElement("td");
  td.textContent = text;
  return td;
}

function renderRow(app) {
  const tr = document.createElement("tr");
  tr.append(cell(app.company), cell(app.role));

  const statusTd = document.createElement("td");
  const select = document.createElement("select");
  select.setAttribute("aria-label", `Status for ${app.company}`);
  for (const s of STATUSES) select.add(new Option(label(s), s, false, s === app.status));
  select.addEventListener("change", async () => {
    await api(`/api/applications/${app.id}`, {
      method: "PATCH",
      body: JSON.stringify({ status: select.value }),
    });
    refreshStats();
  });
  statusTd.append(select);
  tr.append(statusTd, cell(app.applied_date));

  const actions = document.createElement("td");
  const del = document.createElement("button");
  del.textContent = "Delete";
  del.className = "danger";
  del.addEventListener("click", async () => {
    if (!confirm(`Delete ${app.company} - ${app.role}?`)) return;
    await api(`/api/applications/${app.id}`, { method: "DELETE" });
    refresh();
  });
  actions.append(del);
  tr.append(actions);
  return tr;
}

async function refreshList() {
  const params = new URLSearchParams();
  if (els.search.value.trim()) params.set("q", els.search.value.trim());
  if (els.filter.value) params.set("status", els.filter.value);
  params.set("sort", els.sort.value);

  const apps = await api(`/api/applications?${params}`);
  els.rows.replaceChildren(...apps.map(renderRow));
  els.empty.hidden = apps.length > 0;
}

async function refreshStats() {
  const s = await api("/api/stats");
  els.stats.replaceChildren();
  const tiles = [
    ["Total", s.total],
    ["Submitted", s.submitted],
    ["Interviews", s.by_status.interview],
    ["Offers", s.by_status.offer],
    ["Response rate", `${s.response_rate_percent}%`],
  ];
  for (const [name, value] of tiles) {
    const div = document.createElement("div");
    div.className = "tile";
    const strong = document.createElement("strong");
    strong.textContent = value;
    const span = document.createElement("span");
    span.textContent = name;
    div.append(strong, span);
    els.stats.append(div);
  }
}

const refresh = () => Promise.all([refreshList(), refreshStats()]);

els.form.addEventListener("submit", async (event) => {
  event.preventDefault();
  els.formError.textContent = "";
  const data = Object.fromEntries(new FormData(els.form));
  for (const key of Object.keys(data)) if (data[key] === "") delete data[key];
  try {
    await api("/api/applications", { method: "POST", body: JSON.stringify(data) });
    els.form.reset();
    els.statusSelect.value = "applied";
    refresh();
  } catch (err) {
    const details = err.body && err.body.details;
    els.formError.textContent = details
      ? Object.entries(details).map(([k, v]) => `${k} ${v}`).join("; ")
      : err.message;
  }
});

let searchTimer;
els.search.addEventListener("input", () => {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(refreshList, 200);
});
els.filter.addEventListener("change", refreshList);
els.sort.addEventListener("change", refreshList);

fillStatusOptions();
refresh();
