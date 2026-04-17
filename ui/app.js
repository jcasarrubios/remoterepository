const state = {
  threadId: null,
  thread: null,
  projectFilter: null,
  profileFilter: null,
  selectedUploadIds: new Set(),
};

const $ = (id) => document.getElementById(id);

async function api(path, opts = {}) {
  const resp = await fetch(path, opts);
  if (!resp.ok) {
    const detail = await resp.text();
    throw new Error(detail || resp.statusText);
  }
  const ct = resp.headers.get("content-type") || "";
  return ct.includes("json") ? resp.json() : resp.text();
}

function toast(msg) {
  const t = $("toast");
  t.textContent = msg;
  t.classList.remove("hidden");
  clearTimeout(toast._t);
  toast._t = setTimeout(() => t.classList.add("hidden"), 3000);
}

async function refreshStatus() {
  try {
    const s = await api("/auth/status");
    $("status").textContent = s.authorized ? "connected" : "not connected";
    $("btn-login").disabled = s.authorized;
  } catch {
    $("status").textContent = "error";
  }
}

async function loadProjects() {
  try {
    const data = await api("/projects");
    const ul = $("projects");
    ul.innerHTML = "";
    (data.projects || []).forEach((p) => {
      const li = document.createElement("li");
      li.textContent = p.name;
      const m = document.createElement("span");
      m.className = "meta";
      m.textContent = `(${(p.threadIds || []).length})`;
      li.appendChild(m);
      li.title = p.summary || "";
      if (state.projectFilter === p.name) li.classList.add("active");
      li.onclick = () => {
        state.projectFilter = state.projectFilter === p.name ? null : p.name;
        state.profileFilter = null;
        renderFilters();
        loadProjects();
        loadProfiles();
        loadThreads();
      };
      ul.appendChild(li);
    });
  } catch (e) { console.error(e); }
}

async function loadProfiles() {
  try {
    const data = await api("/profiles");
    const ul = $("profiles");
    ul.innerHTML = "";
    data.slice(0, 100).forEach((p) => {
      const li = document.createElement("li");
      li.textContent = p.names && p.names[0] ? p.names[0] : p.email;
      const m = document.createElement("span");
      m.className = "meta";
      m.textContent = `(${p.messageCount})`;
      li.appendChild(m);
      li.title = p.email;
      if (state.profileFilter === p.email) li.classList.add("active");
      li.onclick = () => {
        state.profileFilter = state.profileFilter === p.email ? null : p.email;
        state.projectFilter = null;
        renderFilters();
        loadProjects();
        loadProfiles();
        loadThreads();
      };
      ul.appendChild(li);
    });
  } catch (e) { console.error(e); }
}

function renderFilters() {
  const chip = $("filter-chip");
  const clear = $("clear-filters");
  const label = state.projectFilter ? `project: ${state.projectFilter}` : state.profileFilter ? `profile: ${state.profileFilter}` : "";
  if (label) {
    chip.textContent = label;
    chip.classList.remove("hidden");
    clear.classList.remove("hidden");
  } else {
    chip.classList.add("hidden");
    clear.classList.add("hidden");
  }
}

async function loadThreads() {
  try {
    const qs = new URLSearchParams();
    if (state.projectFilter) qs.set("project", state.projectFilter);
    if (state.profileFilter) qs.set("profile", state.profileFilter);
    const data = await api(`/threads?${qs.toString()}`);
    const ul = $("threads");
    ul.innerHTML = "";
    data.forEach((t) => {
      const li = document.createElement("li");
      li.innerHTML = `<div class="subject">${escapeHtml(t.subject)}</div><div class="snippet">${escapeHtml(t.snippet.slice(0, 140))}</div>`;
      if (state.threadId === t.id) li.classList.add("active");
      li.onclick = () => openThread(t.id);
      ul.appendChild(li);
    });
  } catch (e) { console.error(e); }
}

async function openThread(id) {
  try {
    state.threadId = id;
    const t = await api(`/threads/${id}`);
    state.thread = t;
    const view = $("thread-view");
    view.innerHTML = `<h4>${escapeHtml(t.subject || "(no subject)")}</h4>` +
      (t.messages || []).map((m) => {
        const from = m.from ? `${m.from.name || ""} <${m.from.email || ""}>` : "";
        return `<div class="message"><div class="hdr">${escapeHtml(from)} &middot; ${escapeHtml(m.date || "")}</div><div class="body">${escapeHtml(m.body || m.snippet || "")}</div></div>`;
      }).join("");
    $("btn-draft").disabled = false;
    loadThreads();
  } catch (e) { toast(e.message); }
}

async function loadUploads() {
  try {
    const items = await api("/uploads");
    const ul = $("uploads");
    ul.innerHTML = "";
    items.forEach((u) => {
      const li = document.createElement("li");
      li.className = "upload-item";
      li.innerHTML = `<input type="checkbox" data-id="${u.id}"/><span class="name" title="${escapeAttr(u.preview)}">${escapeHtml(u.filename)}</span><button class="link" data-del="${u.id}">x</button>`;
      const cb = li.querySelector("input");
      cb.checked = state.selectedUploadIds.has(u.id);
      cb.onchange = () => {
        if (cb.checked) state.selectedUploadIds.add(u.id);
        else state.selectedUploadIds.delete(u.id);
      };
      li.querySelector("[data-del]").onclick = async () => {
        await api(`/uploads/${u.id}`, { method: "DELETE" });
        state.selectedUploadIds.delete(u.id);
        loadUploads();
      };
      ul.appendChild(li);
    });
  } catch (e) { console.error(e); }
}

$("btn-login").onclick = async () => {
  $("status").textContent = "opening OAuth…";
  try {
    await api("/auth/login", { method: "POST" });
    toast("Connected");
    refreshStatus();
  } catch (e) { toast(e.message); $("status").textContent = "not connected"; }
};

$("btn-sync").onclick = async () => {
  $("btn-sync").disabled = true;
  try {
    const r = await api("/sync", { method: "POST" });
    toast(`Synced ${r.fetched} threads (total ${r.totalThreads})`);
    await Promise.all([loadProjects(), loadProfiles(), loadThreads()]);
  } catch (e) { toast(e.message); }
  $("btn-sync").disabled = false;
};

$("btn-regen").onclick = async () => {
  $("btn-regen").disabled = true;
  try { await api("/projects/regenerate", { method: "POST" }); toast("Reclustered"); loadProjects(); loadThreads(); }
  catch (e) { toast(e.message); }
  $("btn-regen").disabled = false;
};

$("clear-filters").onclick = () => {
  state.projectFilter = null;
  state.profileFilter = null;
  renderFilters();
  loadProjects();
  loadProfiles();
  loadThreads();
};

$("upload-form").onsubmit = async (e) => {
  e.preventDefault();
  const file = $("upload-input").files[0];
  if (!file) return;
  const fd = new FormData();
  fd.append("file", file);
  const tag = $("upload-tag").value.trim();
  if (tag) fd.append("tag", tag);
  try {
    await api("/uploads", { method: "POST", body: fd });
    $("upload-input").value = "";
    $("upload-tag").value = "";
    loadUploads();
    toast("Uploaded");
  } catch (e) { toast(e.message); }
};

$("btn-draft").onclick = async () => {
  if (!state.threadId) return;
  $("btn-draft").disabled = true;
  $("draft-body").value = "Generating…";
  try {
    const r = await api("/responses/draft", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({
        thread_id: state.threadId,
        upload_ids: [...state.selectedUploadIds],
        tone: $("tone").value,
        instructions: $("instructions").value || null,
      }),
    });
    $("draft-body").value = r.body || "";
    $("draft-to").value = r.to || "";
    $("draft-subject").value = r.subject || "";
    $("btn-save-draft").disabled = false;
    $("btn-send").disabled = false;
    state.lastDraft = r;
  } catch (e) { toast(e.message); $("draft-body").value = ""; }
  $("btn-draft").disabled = false;
};

async function sendDraft(asDraft) {
  if (!state.threadId) return;
  try {
    await api("/responses/send", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({
        thread_id: state.threadId,
        body: $("draft-body").value,
        to: $("draft-to").value,
        subject: $("draft-subject").value,
        in_reply_to: state.lastDraft ? state.lastDraft.inReplyTo : null,
        as_draft: asDraft,
      }),
    });
    toast(asDraft ? "Draft saved" : "Sent");
  } catch (e) { toast(e.message); }
}
$("btn-save-draft").onclick = () => sendDraft(true);
$("btn-send").onclick = () => { if (confirm("Send this reply?")) sendDraft(false); };

function escapeHtml(s) { return String(s || "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])); }
function escapeAttr(s) { return escapeHtml(s).slice(0, 200); }

(async function init() {
  await refreshStatus();
  await Promise.all([loadProjects(), loadProfiles(), loadThreads(), loadUploads()]);
})();
