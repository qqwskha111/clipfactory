// ===== Хранилище состояния (для восстановления после F5) =====
const LS_PAGE = "clipfactory_page";
const LS_JOB = "clipfactory_job";

function savePage(p) { try { localStorage.setItem(LS_PAGE, p); } catch {} }
function saveJob(id) { if (id) localStorage.setItem(LS_JOB, id); else localStorage.removeItem(LS_JOB); }
function loadPage() { try { return localStorage.getItem(LS_PAGE); } catch { return null; } }
function loadJob() { try { return localStorage.getItem(LS_JOB); } catch { return null; } }

// ===== Общие переменные =====
let currentJobId = null;
let pollTimer = null;
let setsTimer = null;
let viewSession = 0;

const form = document.getElementById("job-form");
const statusEl = document.getElementById("status");
const urlField = document.getElementById("url-field");
const uploadField = document.getElementById("upload-field");
let mode = "url";

// ===== Утилиты =====
function formatDuration(seconds) {
  if (!seconds || seconds <= 0) return "";
  const m = Math.floor(seconds / 60), s = Math.floor(seconds % 60);
  return m > 0 ? `${m} мин ${s} сек` : `${s} сек`;
}

function formatTime(sec) {
  const m = Math.floor(sec / 60), s = Math.floor(sec % 60);
  return `${m}:${String(s).padStart(2, "0")}`;
}

function getJobTitle(job) {
  if (job.title) return job.title;
  if (job.source_url) {
    try { return new URL(job.source_url).hostname; } catch { return job.source_url; }
  }
  return job.source_type || "Без названия";
}

const STATUS_TEXT = {
  queued: "В очереди", downloading: "Скачиваем видео", transcribing: "Распознаём речь",
  analyzing: "Ищем интересные моменты", selecting: "Выбираем лучшие фрагменты",
  rendering: "Нарезаем клипы", done: "Готово", paused: "Приостановлено",
  cancelled: "Отменено", error: "Ошибка",
};

const STATUS_SHORT = {
  queued: "В очереди", downloading: "Скачивание", transcribing: "Распознавание",
  analyzing: "Анализ", selecting: "Выбор", rendering: "Рендер",
  done: "Готово", paused: "Пауза", cancelled: "Отменено", error: "Ошибка",
};

const ACTIVE_STATUSES = ["queued","downloading","transcribing","analyzing","selecting","rendering"];

function parseServerDate(str) {
  if (!str) return null;
  // Python отдаёт UTC без маркера — добавляем Z, чтобы JS не считал локальным
  if (typeof str === "string" && !str.endsWith("Z") && !/[+-]\d{2}:?\d{2}$/.test(str)) {
    str = str + "Z";
  }
  return new Date(str);
}

function remainingTime(job) {
  if (!job.estimated_duration || !job.started_at) return null;
  if (["done","error","cancelled","paused"].includes(job.status)) return null;
  const started = parseServerDate(job.started_at);
  if (!started) return null;
  const elapsed = (Date.now() - started.getTime()) / 1000;
  return Math.max(0, job.estimated_duration - elapsed);
}

// ===== Навигация =====
function switchPage(page) {
  document.querySelectorAll(".nav-item").forEach((b) => b.classList.toggle("active", b.dataset.page === page));
  document.querySelectorAll(".page").forEach((p) => p.classList.remove("active"));
  const el = document.getElementById(`page-${page}`);
  if (el) el.classList.add("active");
  savePage(page);
  if (page === "sets") {
    loadSets();
  } else {
    clearSetsTimer();
  }
  if (page === "create") {
    document.getElementById("expanded-set").hidden = true;
    const fp = document.querySelector("#page-create > .panel");
    if (fp) fp.hidden = false;
  }
}

document.querySelectorAll(".nav-item").forEach((btn) => {
  btn.addEventListener("click", () => switchPage(btn.dataset.page));
});

// ===== Табы / жанры / длина =====
document.querySelectorAll(".tab").forEach((tab) => {
  tab.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach((i) => i.classList.remove("active"));
    tab.classList.add("active");
    mode = tab.dataset.mode;
    urlField.hidden = mode !== "url";
    uploadField.hidden = mode !== "upload";
  });
});

document.querySelectorAll(".genre-card").forEach((card) => {
  card.addEventListener("click", () => {
    document.querySelectorAll(".genre-card").forEach((c) => c.classList.remove("active"));
    card.classList.add("active");
    form.genre.value = card.dataset.genre;
  });
});

document.querySelectorAll(".length-card").forEach((card) => {
  card.addEventListener("click", () => {
    document.querySelectorAll(".length-card").forEach((c) => c.classList.remove("active"));
    card.classList.add("active");
    form.min_duration.value = card.dataset.min;
    form.max_duration.value = card.dataset.max;
  });
});

// ===== Создание =====
form.addEventListener("submit", async (event) => {
  event.preventDefault();
  statusEl.textContent = "Создаём задачу...";
  statusEl.className = "status";

  try {
    let response;
    if (mode === "url") {
      const payload = {
        url: form.url.value.trim(),
        title: form.title.value.trim() || null,
        clips_count: Number(form.clips_count.value),
        min_duration: Number(form.min_duration.value),
        max_duration: Number(form.max_duration.value),
        aspect: form.aspect.value,
        genre: form.genre.value,
        subtitles: form.subtitles.checked,
        use_llm: form.use_llm.checked,
        detect_scenes: form.detect_scenes.checked,
        language: form.language.value.trim() || null,
      };
      response = await fetch("/api/jobs", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
    } else {
      const formData = new FormData(form);
      formData.set("subtitles", form.subtitles.checked);
      formData.set("use_llm", form.use_llm.checked);
      formData.set("detect_scenes", form.detect_scenes.checked);
      formData.set("genre", form.genre.value);
      if (!formData.get("language")) formData.set("language", "");
      response = await fetch("/api/jobs/upload", { method: "POST", body: formData });
    }

    if (!response.ok) throw new Error((await response.text()) || "Ошибка создания задачи");
    const job = await response.json();
    switchPage("create");
    openSet(job);
  } catch (error) {
    statusEl.textContent = `Ошибка: ${error.message}`;
    statusEl.className = "status error";
  }
});

// ===== Поллинг =====
function stopPolling() {
  if (pollTimer) { clearTimeout(pollTimer); pollTimer = null; }
}

function clearSetsTimer() {
  if (setsTimer) { clearTimeout(setsTimer); setsTimer = null; }
}

async function pollSet(jobId, session) {
  stopPolling();
  const tick = async () => {
    try {
      const res = await fetch(`/api/jobs/${jobId}`);
      if (!res.ok) throw new Error("Нет ответа от сервера");
      const job = await res.json();
      if (session !== viewSession) return;
      renderSet(job);
      if (["done","error","cancelled"].includes(job.status)) {
        stopPolling();
        saveJob(null);
        return;
      }
      pollTimer = setTimeout(tick, 2000);
    } catch (error) {
      if (session !== viewSession) return;
      const st = document.getElementById("set-status");
      st.textContent = `Ошибка: ${error.message}`;
      st.className = "status error";
      stopPolling();
    }
  };
  await tick();
}

// ===== Открытие / рендер сета =====
function openSet(job) {
  clearSetsTimer();
  stopPolling();
  viewSession += 1;
  const session = viewSession;

  currentJobId = job.id;
  saveJob(job.id);

  switchPage("create");
  const fp = document.querySelector("#page-create > .panel");
  if (fp) fp.hidden = true;
  document.getElementById("expanded-set").hidden = false;

  renderSet(job);

  if (ACTIVE_STATUSES.includes(job.status) || job.status === "paused") {
    pollSet(job.id, session);
  }
  window.scrollTo(0, 0);
}

function renderSet(job) {
  document.getElementById("set-title").textContent = getJobTitle(job);
  document.getElementById("set-meta").textContent =
    `${new Date(job.created_at).toLocaleString()} · ${job.clips ? job.clips.length : 0} клипов`;

  const setStatus = document.getElementById("set-status");
  setStatus.textContent = `Статус: ${STATUS_TEXT[job.status] || job.status}`;
  setStatus.className = "status";
  if (job.status === "done") setStatus.classList.add("success");
  if (job.status === "error") { setStatus.classList.add("error"); setStatus.textContent += `\n${job.error || ""}`; }

  const setProgressWrap = document.getElementById("set-progress-wrap");
  setProgressWrap.hidden = false;
  setProgressWrap.classList.toggle("paused", job.status === "paused");
  document.getElementById("set-progress-bar").style.width = `${job.progress || 0}%`;

  const rem = remainingTime(job);
  const setTime = document.getElementById("set-time");
  if (rem !== null) {
    setTime.textContent = `Осталось примерно: ${formatDuration(rem)}`;
  } else if (job.status === "paused") {
    setTime.textContent = "Задача на паузе. Возобнови через ⚙ в списке сетов.";
  } else if (job.started_at && !job.estimated_duration) {
    setTime.textContent = "Оцениваем время...";
  } else if (job.status === "queued") {
    setTime.textContent = "Ждём worker...";
  } else if (job.status === "downloading") {
    setTime.textContent = "Скачиваем...";
  } else {
    setTime.textContent = "";
  }
  const setClips = document.getElementById("set-clips");
  const setDownload = document.getElementById("set-download");
  if (job.clips && job.clips.length > 0) {
    renderSetClips(job.clips);
    setDownload.hidden = false;
    setDownload.href = `/api/jobs/${job.id}/download`;
  } else {
    setClips.innerHTML = "";
    setDownload.hidden = true;
  }
}

function renderSetClips(clips) {
  const container = document.getElementById("set-clips");
  container.innerHTML = "";
  clips.forEach((clip) => {
    const card = document.createElement("div");
    card.className = "clip";
    const video = document.createElement("video");
    video.controls = true; video.preload = "metadata"; video.src = clip.url;
    if (clip.thumbnail_url) video.poster = clip.thumbnail_url;
    const body = document.createElement("div");
    body.className = "clip-body";
    const title = document.createElement("div");
    title.className = "clip-title"; title.textContent = clip.title || `Клип ${clip.index}`;
    const meta = document.createElement("div");
    meta.className = "clip-meta";
    meta.textContent = `${formatTime(clip.start)} — ${formatTime(clip.end)} · ${clip.duration.toFixed(1)} сек`;
    const link = document.createElement("a");
    link.href = clip.url; link.target = "_blank"; link.textContent = "Открыть / скачать";
    body.append(title, meta, link);
    card.append(video, body);
    container.appendChild(card);
  });
}

document.getElementById("back-to-sets").addEventListener("click", () => {
  viewSession += 1;
  stopPolling();
  saveJob(null);
  switchPage("sets");
});

// ===== Список сетов =====
async function loadSets(silent = false) {
  const list = document.getElementById("sets-list");
  if (!silent) list.innerHTML = "<p class='muted'>Загрузка...</p>";
  try {
    const res = await fetch("/api/jobs?limit=50");
    if (!res.ok) { if (!silent) list.innerHTML = "<p class='muted error'>Ошибка загрузки</p>"; return; }
    const jobs = await res.json();
    if (jobs.length === 0) {
      list.innerHTML = "<p class='muted'>Пока нет сетов. Создай первый на странице «Создать».</p>";
      return;
    }
    list.innerHTML = "";
    let hasActive = false;
    jobs.forEach((job) => {
      if (ACTIVE_STATUSES.includes(job.status) || job.status === "paused") hasActive = true;

      const card = document.createElement("div");
      card.className = "set-card";

      const info = document.createElement("div");
      info.className = "set-card-info";
      const title = document.createElement("div");
      title.className = "set-card-title";
      title.textContent = getJobTitle(job);
      const meta = document.createElement("div");
      meta.className = "set-card-meta";
      meta.textContent = `${new Date(job.created_at).toLocaleString()} · ${job.clips ? job.clips.length : 0} клипов`;
      info.append(title, meta);

      const status = document.createElement("div");
      const cls = job.status === "done" ? "done"
        : (job.status === "error" || job.status === "cancelled") ? "error"
        : job.status === "paused" ? "paused" : "processing";
      status.className = `set-card-status ${cls}`;
      const rem = remainingTime(job);
      const timeStr = rem !== null ? ` · ~${formatDuration(rem)}` 
        : (job.started_at && !job.estimated_duration ? " · оценка..." : "");
      status.textContent = `${STATUS_SHORT[job.status] || job.status} · ${job.progress}%${timeStr}`;

      const actions = document.createElement("div");
      actions.className = "set-card-actions";

      // Готовые: перерендер + удалить
      if (job.status === "done" && job.clips && job.clips.length > 0) {
        const b = document.createElement("button");
        b.textContent = "↻ Перерендер";
        b.addEventListener("click", (e) => { e.stopPropagation(); openRerenderModal(job.id); });
        actions.appendChild(b);

        const del = document.createElement("button");
        del.textContent = "🗑";
        del.title = "Удалить сет";
        del.addEventListener("click", (e) => { e.stopPropagation(); deleteSet(job.id); });
        actions.appendChild(del);
      }

      // Активные и на паузе: управление
      if (ACTIVE_STATUSES.includes(job.status) || job.status === "paused") {
        const b = document.createElement("button");
        b.textContent = "⚙";
        b.addEventListener("click", (e) => { e.stopPropagation(); openControlModal(job); });
        actions.appendChild(b);
      }

      // Ошибки: повторить + удалить
      if (job.status === "error") {
        const retry = document.createElement("button");
        retry.textContent = "↻ Повторить";
        retry.addEventListener("click", async (e) => {
          e.stopPropagation();
          try {
            const r = await fetch(`/api/jobs/${job.id}/retry`, { method: "POST" });
            if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || "Ошибка запуска");
            loadSets(true);
          } catch (err) {
            alert(err.message);
          }
        });
        actions.appendChild(retry);

        const del = document.createElement("button");
        del.textContent = "🗑";
        del.title = "Удалить сет";
        del.addEventListener("click", (e) => { e.stopPropagation(); deleteSet(job.id); });
        actions.appendChild(del);
      }

      // Отменённые: удалить
      if (job.status === "cancelled") {
        const del = document.createElement("button");
        del.textContent = "🗑";
        del.title = "Удалить сет";
        del.addEventListener("click", (e) => { e.stopPropagation(); deleteSet(job.id); });
        actions.appendChild(del);
      }

      card.append(info, status, actions);
      card.addEventListener("click", () => openSet(job));
      list.appendChild(card);
    });

    clearSetsTimer();
    if (hasActive) {
      setsTimer = setTimeout(() => {
        if (loadPage() === "sets") loadSets(true);
      }, 5000);
    }
  } catch (error) {
    console.error(error);
    if (!silent) list.innerHTML = "<p class='muted error'>Ошибка загрузки</p>";
  }
}

// ===== Удаление сета =====
async function deleteSet(jobId) {
  if (!confirm("Удалить сет и все его файлы?")) return;
  try {
    const r = await fetch(`/api/jobs/${jobId}`, { method: "DELETE" });
    if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || "Ошибка удаления");
    if (currentJobId === jobId) { saveJob(null); stopPolling(); }
    loadSets();
  } catch (err) {
    alert(err.message);
  }
}

// ===== Модалка перерендера =====
let currentRerenderJobId = null;
function openRerenderModal(jobId) {
  currentRerenderJobId = jobId;
  document.getElementById("rerender-modal").hidden = false;
  document.getElementById("rerender-status").textContent = "";
}
function closeRerenderModal() {
  document.getElementById("rerender-modal").hidden = true;
  currentRerenderJobId = null;
}
document.getElementById("rerender-cancel").addEventListener("click", closeRerenderModal);
document.getElementById("rerender-confirm").addEventListener("click", async () => {
  if (!currentRerenderJobId) return;
  const subtitles = document.getElementById("rerender-subtitles").checked;
  const aspect = document.getElementById("rerender-aspect").value;
  const st = document.getElementById("rerender-status");
  st.textContent = "Запускаю перерендер..."; st.className = "status";
  try {
    const r = await fetch(`/api/jobs/${currentRerenderJobId}/rerender?subtitles=${subtitles}&aspect=${aspect}`, { method: "POST" });
    if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || "Ошибка перерендера");
    st.textContent = "Перерендер запущен!"; st.className = "status success";
    const id = currentRerenderJobId;
    setTimeout(() => { closeRerenderModal(); openSet({ id }); }, 1200);
  } catch (e) { st.textContent = `Ошибка: ${e.message}`; st.className = "status error"; }
});

// ===== Модалка управления =====
let currentControlJob = null;
function openControlModal(job) {
  currentControlJob = job;
  document.getElementById("control-modal").hidden = false;
  document.getElementById("control-job-info").textContent = getJobTitle(job);
  document.getElementById("control-status").textContent = "";
  const paused = job.status === "paused";
  document.getElementById("control-pause").hidden = paused;
  document.getElementById("control-resume").hidden = !paused;
}
function closeControlModal() {
  document.getElementById("control-modal").hidden = true;
  currentControlJob = null;
}
document.getElementById("control-close").addEventListener("click", closeControlModal);
document.getElementById("control-pause").addEventListener("click", async () => {
  if (!currentControlJob) return;
  const st = document.getElementById("control-status");
  try {
    const r = await fetch(`/api/jobs/${currentControlJob.id}/pause`, { method: "POST" });
    if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || "Ошибка паузы");
    st.textContent = "Задача приостановлена"; st.className = "status success";
    setTimeout(() => { closeControlModal(); refreshCurrentView(); }, 1200);
  } catch (e) { st.textContent = `Ошибка: ${e.message}`; st.className = "status error"; }
});
document.getElementById("control-resume").addEventListener("click", async () => {
  if (!currentControlJob) return;
  const st = document.getElementById("control-status");
  try {
    const r = await fetch(`/api/jobs/${currentControlJob.id}/resume`, { method: "POST" });
    if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || "Ошибка возобновления");
    st.textContent = "Задача возобновлена"; st.className = "status success";
    const id = currentControlJob.id;
    setTimeout(() => { closeControlModal(); openSet({ id }); }, 1200);
  } catch (e) { st.textContent = `Ошибка: ${e.message}`; st.className = "status error"; }
});
document.getElementById("control-cancel").addEventListener("click", async () => {
  if (!currentControlJob) return;
  if (!confirm("Отменить сет? Все файлы будут удалены.")) return;
  const st = document.getElementById("control-status");
  try {
    const r = await fetch(`/api/jobs/${currentControlJob.id}/cancel`, { method: "POST" });
    if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || "Ошибка отмены");
    st.textContent = "Сет отменён"; st.className = "status success";
    setTimeout(() => { closeControlModal(); refreshCurrentView(); }, 1200);
  } catch (e) { st.textContent = `Ошибка: ${e.message}`; st.className = "status error"; }
});

function refreshCurrentView() {
  if (loadPage() === "sets") loadSets(true);
}

// ===== Восстановление при загрузке страницы =====
(async function init() {
  const page = loadPage() || "create";
  switchPage(page);

  if (page === "create") {
    const jobId = loadJob();
    if (jobId) {
      try {
        const res = await fetch(`/api/jobs/${jobId}`);
        if (res.ok) {
          const job = await res.json();
          if (ACTIVE_STATUSES.includes(job.status) || job.status === "paused") {
            openSet(job);
          } else {
            saveJob(null);
          }
        } else {
          saveJob(null);
        }
      } catch { saveJob(null); }
    }
  }
})();