const $ = id => document.getElementById(id);

const api = async (path, opts) => {
  const r = await fetch("/api" + path, opts);
  if (!r.ok) {
    let msg = r.status;
    try { msg = (await r.json()).detail || msg; } catch (e) {}
    throw new Error(msg);
  }
  return r.json();
};

/* ---------- навигация ---------- */
document.querySelectorAll("nav a").forEach(a =>
  a.onclick = e => { e.preventDefault(); showPage(a.dataset.page); });

function showPage(name) {
  document.querySelectorAll(".page").forEach(p => p.hidden = p.id !== "page-" + name);
  document.querySelectorAll("nav a").forEach(a => a.classList.toggle("active", a.dataset.page === name));
  if (name === "jobs") loadJobs();
  if (name === "cartoon") loadProjects();
}

/* ---------- формы задач ---------- */
function jobParams(p) {
  return {
    clips_count: +$(p + "-count").value,
    min_duration: +$(p + "-min").value,
    max_duration: +$(p + "-max").value,
    aspect: $(p + "-aspect").value,
    genre: $(p + "-genre").value,
    subtitles: $(p + "-sub").checked,
    use_llm: $(p + "-llm").checked,
    detect_scenes: $(p + "-scenes").checked,
    language: $(p + "-lang").value || null,
  };
}

$("form-url").onsubmit = async e => {
  e.preventDefault();
  try {
    await api("/jobs", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url: $("n-url").value, title: $("n-title").value || null, ...jobParams("n") }),
    });
    showPage("jobs");
  } catch (err) { alert(err.message); }
};

$("form-up").onsubmit = async e => {
  e.preventDefault();
  const fd = new FormData();
  fd.append("file", $("u-file").files[0]);
  fd.append("title", $("u-title").value);
  for (const [k, v] of Object.entries(jobParams("u"))) fd.append(k, v === null ? "" : String(v));
  try {
    await api("/jobs/upload", { method: "POST", body: fd });
    showPage("jobs");
  } catch (err) { alert(err.message); }
};

/* ---------- список задач ---------- */
const STATUS_RU = {
  queued: "в очереди", downloading: "скачивание", transcribing: "транскрибация",
  analyzing: "анализ", selecting: "отбор", rendering: "рендер", scripting: "сценарий",
  done: "готово", error: "ошибка", paused: "пауза", cancelled: "отменена",
};
let pollTimer = null;

function ensureTimer() {
  if (pollTimer) return;
  pollTimer = setInterval(() => {
    if (!$("page-jobs").hidden) loadJobs();
    else if (!$("page-cartoon").hidden) loadProjects();
  }, 2500);
}

async function loadJobs() {
  const jobs = await api("/jobs?limit=30");
  $("jobs-list").innerHTML = jobs.map(jobCard).join("") || `<p class="muted">Задач пока нет.</p>`;
  if (jobs.some(j => !["done", "error", "cancelled"].includes(j.status))) ensureTimer();
}

function jobCard(j) {
  const busy = !["done", "error", "cancelled", "paused"].includes(j.status);
  return `<div class="card job ${j.status}">
    <div class="job-head">
      <b>${j.title || j.source_type}</b>
      <span class="badge st-${j.status}">${STATUS_RU[j.status] || j.status}</span>
      ${j.episode_index ? `<span class="badge">серия ${j.episode_index}</span>` : ""}
      <span class="muted">${new Date(j.created_at).toLocaleString("ru-RU")}</span>
    </div>
    <div class="bar"><i style="width:${j.progress}%"></i></div>
    ${j.error ? `<div class="err">${j.error}</div>` : ""}
    ${j.clips.length ? `<div class="clips">${j.clips.map(clipCard).join("")}</div>` : ""}
    <div class="row btns">
      ${busy ? `<button onclick="jobAction('${j.id}','pause')">⏸ Пауза</button>` : ""}
      ${j.status === "paused" ? `<button onclick="jobAction('${j.id}','resume')">▶ Продолжить</button>` : ""}
      ${j.status === "error" ? `<button onclick="jobAction('${j.id}','retry')">🔁 Повторить</button>` : ""}
      ${j.status === "done" ? `<button onclick="jobAction('${j.id}','rerender')">🎞 Перерендер</button>
        <a class="btn" href="/api/jobs/${j.id}/download">⬇ ZIP</a>` : ""}
      <button class="danger" onclick="jobAction('${j.id}','cancel')">✕ Отменить</button>
    </div>
  </div>`;
}

function clipCard(c) {
  return `<div class="clip">
    <img src="${c.thumbnail_url || ""}" alt="" onerror="this.style.display='none'">
    <div class="clip-t">${c.title || "Клип " + c.index}</div>
    <div class="muted">${c.start.toFixed(1)}–${c.end.toFixed(1)}с · ${(c.score ?? 0).toFixed(2)}</div>
    <button onclick="play('${c.url}')">▶ Смотреть</button>
  </div>`;
}

async function jobAction(id, act) {
  try {
    if (act === "cancel" && !confirm("Отменить и удалить задачу?")) return;
    if (act === "rerender") await api(`/jobs/${id}/rerender?subtitles=true`);
    else await api(`/jobs/${id}/${act}`, { method: "POST" });
    loadJobs();
  } catch (e) { alert(e.message); }
}

/* ---------- мультики: проекты и серии ---------- */
async function loadProjects() {
  const ps = await api("/cartoon/projects");
  $("cp-list").innerHTML = ps.map(p => `
    <details class="card proj" ${p.episode_count ? "" : "open"}>
      <summary><b>🎭 ${p.title}</b> <span class="badge">${p.format}</span>
        <span class="muted">серий: ${p.episode_count}</span>
        <button class="danger sm" onclick="event.preventDefault();delProject('${p.id}')">✕</button></summary>
      <div class="eps">
        ${p.episodes.map(e => `
          <div class="ep">
            <span>№${e.index} · ${e.title || ""}</span>
            <span class="badge st-${e.status}">${STATUS_RU[e.status] || e.status} ${e.progress || 0}%</span>
            ${e.url ? `<button onclick="play('${e.url}')">▶</button>` : ""}
          </div>`).join("") || `<p class="muted">Серий пока нет — добавь первую ниже.</p>`}
      </div>
      <div class="row">
        <input id="ep-${p.id}" placeholder="Промт новой серии…">
        <button onclick="addEpisode('${p.id}')">+ Серия</button>
      </div>
    </details>`).join("");
  ensureTimer();
}

async function createProject() {
  try {
    await api("/cartoon/projects", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title: $("cp-title").value, prompt: $("cp-prompt").value, format: $("cp-format").value }),
    });
    $("cp-title").value = ""; $("cp-prompt").value = "";
    loadProjects();
  } catch (e) { alert(e.message); }
}

async function addEpisode(pid) {
  try {
    await api(`/cartoon/projects/${pid}/episodes`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ prompt: $("ep-" + pid).value, hd: false }),
    });
    loadProjects();
  } catch (e) { alert(e.message); }
}

async function delProject(id) {
  if (!confirm("Удалить проект со всеми сериями?")) return;
  await api("/cartoon/projects/" + id, { method: "DELETE" });
  loadProjects();
}

async function oneOff() {
  try {
    await api("/cartoon", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ prompt: $("one-prompt").value, format: $("one-format").value, hd: $("one-hd").checked }),
    });
    showPage("jobs");   // одиночный ролик виден в общем списке задач
  } catch (e) { alert(e.message); }
}

/* ---------- плеер ---------- */
function play(url) {
  $("modal-body").innerHTML = `<video controls autoplay src="${url}"></video>`;
  $("modal").hidden = false;
}
function closeModal() {
  $("modal").hidden = true;
  $("modal-body").innerHTML = "";
}

loadJobs();