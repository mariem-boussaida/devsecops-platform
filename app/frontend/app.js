// Le frontend appelle l'API via le reverse proxy nginx (/api -> backend), donc pas de CORS.
const API = "/api/tasks";
const list = document.getElementById("tasks");

async function api(url, opts = {}) {
  const r = await fetch(url, { headers: { "Content-Type": "application/json" }, ...opts });
  if (!r.ok) throw new Error(`HTTP ${r.status}`);
  return r.status === 204 ? null : r.json();
}

// textContent uniquement (jamais innerHTML) pour éviter les XSS
function render(tasks) {
  list.replaceChildren(...tasks.map((t) => {
    const li = document.createElement("li");
    if (t.done) li.classList.add("done");
    const cb = document.createElement("input");
    cb.type = "checkbox"; cb.checked = t.done;
    cb.onchange = () => api(`${API}/${t.id}`, { method: "PATCH", body: JSON.stringify({ done: cb.checked }) }).then(load);
    const title = document.createElement("span");
    title.className = "t"; title.textContent = t.title;
    const prio = document.createElement("span");
    prio.className = `prio ${t.priority}`; prio.textContent = t.priority;
    const del = document.createElement("button");
    del.className = "del"; del.textContent = "✕"; del.title = "Supprimer";
    del.onclick = () => api(`${API}/${t.id}`, { method: "DELETE" }).then(load);
    li.append(cb, title, prio, del);
    return li;
  }));
}

async function load() { render(await api(API)); }

async function health() {
  const el = document.getElementById("status");
  try { const h = await api("/health"); el.textContent = `API ${h.version}`; el.className = "badge ok"; }
  catch { el.textContent = "API indisponible"; el.className = "badge ko"; }
}

document.getElementById("task-form").onsubmit = async (e) => {
  e.preventDefault();
  const title = document.getElementById("title");
  await api(API, { method: "POST", body: JSON.stringify({ title: title.value, priority: document.getElementById("priority").value }) });
  title.value = "";
  load();
};

health();
load().catch(() => {});
