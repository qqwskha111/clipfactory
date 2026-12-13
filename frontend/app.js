const form = document.getElementById("job-form");
const statusEl = document.getElementById("status");
const progressWrap = document.getElementById("progress-wrap");
const progressBar = document.getElementById("progress-bar");
const timeRemainingEl = document.getElementById("time-remaining");
const resultSection = document.getElementById("result");
const clipsEl = document.getElementById("clips");
const jobsEl = document.getElementById("jobs");
const downloadZipEl = document.getElementById("download-zip");

const urlField = document.getElementById("url-field");
const uploadField = document.getElementById("upload-field");

let mode = "url";
let currentJobId = null;
let pollTimer = null;

document.querySelectorAll(".tab").forEach((tab) => {
  tab.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach((item) => item.classList.remove("active"));
    tab.classList.add("active");
    mode = tab.dataset.mode;
    urlField.hidden = mode !== "url";
    uploadField.hidden = mode !== "upload";
  });
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  stopPolling();

  statusEl.textContent = "Создаём задачу...";
  statusEl.className = "status";
  progressWrap.hidden = false;
  progressBar.style.width = "0%";
  timeRemainingEl.textContent = "";
  clipsEl.innerHTML = "";
  resultSection.hidden = true;
  downloadZipEl.hidden = true;

  try {
    let response;

    if (mode === "url") {
      const payload = {
        url: form.url.value.trim(),
        clips_count: Number(form.clips_count.value),
        min_duration: Number(form.min_duration.value),
        max_duration: Number(form.max_duration.value),
        aspect: form.aspect.value,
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
      if (!formData.get("language")) formData.set("language", "");

      response = await fetch("/api/jobs/upload", {
        method: "POST",
        body: formData,
      });
    }

    if (!response.ok) {
      const errorText = await response.text();
      throw new Error(errorText || "Ошибка создания задачи");
    }

    const job = await response.json();
    currentJobId = job.id;
    renderJob(job);
    pollJob(job.id);
    loadJobs();
  } catch (error) {
    statusEl.textContent = `Ошибка: ${error.message}`;
    statusEl.className = "status error";
    progressWrap.hidden = true;
  }
});

async function pollJob(jobId) {
  stopPolling();

  const tick = async () => {
    try {
      const response = await fetch(`/api/jobs/${jobId}`);
      if (!response.ok) throw new Error("Не удалось получить статус");

      const job = await response.json();
      currentJobId = job.id;
      renderJob(job);

      if (job.status === "done" || job.status === "error" || job.status === "cancelled") {
        stopPolling();
        loadJobs();
        return;
      }

      pollTimer = setTimeout(tick, 2000);
    } catch (error) {
      statusEl.textContent = `Ошибка: ${error.message}`;
      statusEl.className = "status error";
      stopPolling();
    }
  };

  await tick();
}

function stopPolling() {
  if (pollTimer) {
    clearTimeout(pollTimer);
    pollTimer = null;
  }
}

function formatDuration(seconds) {
  if (!seconds || seconds <= 0) return "";
  const mins = Math.floor(seconds / 60);
  const secs = Math.floor(seconds % 60);
  if (mins > 0) return `${mins} мин ${secs} сек`;
  return `${secs} сек`;
}

function formatTime(seconds) {
  if (!seconds && seconds !== 0) return "";
  const minutes = Math.floor(seconds / 60);
  const secs = Math.floor(seconds % 60);
  return `${minutes}:${secs.toString().padStart(2, "0")}`;
}

function renderJob(job) {
  const statusText = {
    queued: "В очереди",
    downloading: "Скачиваем видео",
    transcribing: "Распознаём речь",
    analyzing: "Ищем интересные моменты",
    selecting: "Выбираем лучшие фрагменты",
    rendering: "Нарезаем клипы",
    done: "Готово",
    paused: "Приостановлено",
    cancelled: "Отменено",
    error: "Ошибка",
  };

  statusEl.textContent = `Статус: ${statusText[job.status] || job.status}`;
  statusEl.className = "status";

  if (job.status === "done") statusEl.classList.add("success");
  if (job.status === "error") {
    statusEl.classList.add("error");
    statusEl.textContent += `\n${job.error || ""}`;
  }

  progressWrap.hidden = false;
  progressBar.style.width = `${job.progress || 0}%`;

  // Время
  if (job.estimated_duration && job.started_at && !["done", "error", "cancelled", "paused"].includes(job.status)) {
    const started = new Date(job.started_at).getTime();
    const elapsed = (Date.now() - started) / 1000;
    const remaining = Math.max(0, job.estimated_duration - elapsed);
    timeRemainingEl.textContent = `Осталось примерно: ${formatDuration(remaining)}`;
  } else if (job.status === "paused") {
    timeRemainingEl.textContent = "Задача на паузе. Нажми «Возобновить» в истории задач.";
  } else {
    timeRemainingEl.textContent = "";
  }

  if (job.clips && job.clips.length > 0) {
    resultSection.hidden = false;
    renderClips(job.clips);
    downloadZipEl.hidden = false;
    downloadZipEl.href = `/api/jobs/${job.id}/download`;
  } else {
    resultSection.hidden = true;
  }
}

function renderClips(clips) {
  clipsEl.innerHTML = "";

  clips.forEach((clip) => {
    const card = document.createElement("div");
    card.className = "clip";

    const video = document.createElement("video");
    video.controls = true;
    video.preload = "metadata";
    video.src = clip.url;
    if (clip.thumbnail_url) video.poster = clip.thumbnail_url;

    const body = document.createElement("div");
    body.className = "clip-body";

    const title = document.createElement("div");
    title.className = "clip-title";
    title.textContent = clip.title || `Клип ${clip.index}`;

    const meta = document.createElement("div");
    meta.className = "clip-meta";
    meta.textContent = `${formatTime(clip.start)} — ${formatTime(clip.end)} · ${clip.duration.toFixed(1)} сек`;

    const link = document.createElement("a");
    link.href = clip.url;
    link.target = "_blank";
    link.textContent = "Открыть / скачать";

    body.appendChild(title);
    body.appendChild(meta);
    body.appendChild(link);
    card.appendChild(video);
    card.appendChild(body);
    clipsEl.appendChild(card);
  });
}

async function loadJobs() {
  try {
    const response = await fetch("/api/jobs?limit=10");
    if (!response.ok) return;

    const jobs = await response.json();
    jobsEl.innerHTML = "";

    jobs.forEach((job) => {
      const item = document.createElement("div");
      item.className = "job-item";

      const left = document.createElement("div");
      left.style.flex = "1";

      const title = document.createElement("div");
      title.textContent = job.source_url || job.source_type;

      const meta = document.createElement("div");
      meta.className = "clip-meta";
      meta.textContent = new Date(job.created_at).toLocaleString();

      left.appendChild(title);
      left.appendChild(meta);

      const right = document.createElement("div");
      right.className = "job-status";
      right.textContent = `${job.status} · ${job.progress}%`;

      item.appendChild(left);
      item.appendChild(right);

      item.addEventListener("click", () => {
        currentJobId = job.id;
        renderJob(job);
        if (!["done", "error", "cancelled", "paused"].includes(job.status)) {
          pollJob(job.id);
        }
      });

      // Кнопка перерендера для готовых задач
      if (job.status === "done" && job.clips && job.clips.length > 0) {
        const rerenderBtn = document.createElement("button");
        rerenderBtn.className = "rerender-btn";
        rerenderBtn.textContent = "↻ Перерендер";
        rerenderBtn.addEventListener("click", (e) => {
          e.stopPropagation();
          openRerenderModal(job.id);
        });
        item.appendChild(rerenderBtn);
      }

      // Кнопка управления для активных задач
      if (["queued", "downloading", "transcribing", "analyzing", "selecting", "rendering", "paused"].includes(job.status)) {
        const controlBtn = document.createElement("button");
        controlBtn.className = "control-btn";
        controlBtn.textContent = "⚙ Управление";
        controlBtn.addEventListener("click", (e) => {
          e.stopPropagation();
          openControlModal(job);
        });
        item.appendChild(controlBtn);
      }

      jobsEl.appendChild(item);
    });
  } catch (error) {
    console.error(error);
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
  const statusEl = document.getElementById("rerender-status");

  statusEl.textContent = "Запускаю перерендер...";
  statusEl.className = "status";

  try {
    const res = await fetch(
      `/api/jobs/${currentRerenderJobId}/rerender?subtitles=${subtitles}&aspect=${aspect}`,
      { method: "POST" }
    );

    if (!res.ok) {
      const data = await res.json().catch(() => ({}));
      throw new Error(data.detail || "Ошибка перерендера");
    }

    statusEl.textContent = "Перерендер запущен! Жди завершения.";
    statusEl.className = "status success";
    setTimeout(() => {
      closeRerenderModal();
      loadJobs();
    }, 1500);
  } catch (error) {
    statusEl.textContent = `Ошибка: ${error.message}`;
    statusEl.className = "status error";
  }
});

// ===== Модалка управления =====
let currentControlJob = null;

function openControlModal(job) {
  currentControlJob = job;
  document.getElementById("control-modal").hidden = false;
  document.getElementById("control-job-info").textContent = job.source_url || "Загруженный файл";
  document.getElementById("control-status").textContent = "";

  const isPaused = job.status === "paused";
  document.getElementById("control-pause").hidden = isPaused;
  document.getElementById("control-resume").hidden = !isPaused;
}

function closeControlModal() {
  document.getElementById("control-modal").hidden = true;
  currentControlJob = null;
}

document.getElementById("control-close").addEventListener("click", closeControlModal);

document.getElementById("control-pause").addEventListener("click", async () => {
  if (!currentControlJob) return;
  const statusEl = document.getElementById("control-status");
  try {
    const res = await fetch(`/api/jobs/${currentControlJob.id}/pause`, { method: "POST" });
    if (!res.ok) {
      const data = await res.json().catch(() => ({}));
      throw new Error(data.detail || "Ошибка паузы");
    }
    statusEl.textContent = "Задача приостановлена";
    statusEl.className = "status success";
    setTimeout(() => {
      closeControlModal();
      loadJobs();
    }, 1500);
  } catch (error) {
    statusEl.textContent = `Ошибка: ${error.message}`;
    statusEl.className = "status error";
  }
});

document.getElementById("control-resume").addEventListener("click", async () => {
  if (!currentControlJob) return;
  const statusEl = document.getElementById("control-status");
  try {
    const res = await fetch(`/api/jobs/${currentControlJob.id}/resume`, { method: "POST" });
    if (!res.ok) {
      const data = await res.json().catch(() => ({}));
      throw new Error(data.detail || "Ошибка возобновления");
    }
    statusEl.textContent = "Задача возобновлена";
    statusEl.className = "status success";
    setTimeout(() => {
      closeControlModal();
      loadJobs();
      pollJob(currentControlJob.id);
    }, 1500);
  } catch (error) {
    statusEl.textContent = `Ошибка: ${error.message}`;
    statusEl.className = "status error";
  }
});

document.getElementById("control-cancel").addEventListener("click", async () => {
  if (!currentControlJob) return;
  if (!confirm("Отменить задачу? Все файлы будут удалены безвозвратно.")) return;

  const statusEl = document.getElementById("control-status");
  try {
    const res = await fetch(`/api/jobs/${currentControlJob.id}/cancel`, { method: "POST" });
    if (!res.ok) {
      const data = await res.json().catch(() => ({}));
      throw new Error(data.detail || "Ошибка отмены");
    }
    statusEl.textContent = "Задача отменена";
    statusEl.className = "status success";
    setTimeout(() => {
      closeControlModal();
      loadJobs();
    }, 1500);
  } catch (error) {
    statusEl.textContent = `Ошибка: ${error.message}`;
    statusEl.className = "status error";
  }
});

loadJobs();