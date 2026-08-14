const STAGE_LABELS = {
  collecting: "1. 키워드 수집",
  drafting: "2. 초안 작성",
  refining: "3. 문체 정제",
  saving: "4. 마크다운 저장",
};

const STATUS_LABEL = {
  pending: "대기",
  running: "진행 중...",
  done: "완료",
  error: "오류",
};

const runBtn = document.getElementById("runBtn");
const stageListEl = document.getElementById("stageList");
const logBox = document.getElementById("logBox");
const previewBox = document.getElementById("previewBox");
const charCount = document.getElementById("charCount");
const archiveList = document.getElementById("archiveList");
const refreshListBtn = document.getElementById("refreshListBtn");

let pollTimer = null;
let lastLogCount = 0;

function renderStages(stages) {
  document.querySelectorAll(".stage").forEach((el) => {
    const key = el.dataset.stage;
    const status = (stages && stages[key]) || "pending";
    el.classList.remove("running", "done", "error");
    if (status !== "pending") el.classList.add(status);
    el.querySelector(".stage-status").textContent = STATUS_LABEL[status] || status;
  });
}

function renderLogs(logs) {
  if (!logs || logs.length === 0) return;
  if (logs.length === lastLogCount) return;
  lastLogCount = logs.length;
  logBox.innerHTML = logs.map((l) => `<p>${escapeHtml(l)}</p>`).join("");
  logBox.scrollTop = logBox.scrollHeight;
}

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str;
  return div.innerHTML;
}

function renderPreview(state) {
  if (state.final_html) {
    previewBox.innerHTML = state.final_html;
    charCount.textContent = `${state.final.length}자`;
  } else if (state.draft) {
    previewBox.innerHTML = `<p class="preview-empty">초안 작성 완료, 문체 정제 대기 중...</p><pre style="white-space:pre-wrap;font-size:13px;">${escapeHtml(state.draft)}</pre>`;
    charCount.textContent = "";
  }
}

async function fetchStatus() {
  const res = await fetch("/api/status");
  const state = await res.json();

  renderStages(state.stages);
  renderLogs(state.logs);
  renderPreview(state);

  const running = state.status === "running";
  runBtn.disabled = running;
  runBtn.textContent = running ? "실행 중..." : "▶ 지금 실행";

  if (running && !pollTimer) {
    pollTimer = setInterval(fetchStatus, 1500);
  }

  if (state.status === "done" && pollTimer) {
    loadArchive();
  }

  if (!running && pollTimer) {
    clearInterval(pollTimer);
    pollTimer = null;
  }
}

async function runPipeline() {
  runBtn.disabled = true;
  runBtn.textContent = "실행 중...";
  lastLogCount = 0;
  const res = await fetch("/api/run", { method: "POST" });
  if (res.status === 409) {
    const data = await res.json();
    alert(data.message);
  }
  if (!pollTimer) {
    pollTimer = setInterval(fetchStatus, 1500);
  }
  fetchStatus();
}

async function loadArchive() {
  const res = await fetch("/api/newsletters");
  const items = await res.json();
  if (items.length === 0) {
    archiveList.innerHTML = '<li class="archive-empty">저장된 뉴스레터가 없습니다.</li>';
    return;
  }
  archiveList.innerHTML = items
    .map((i) => `<li data-filename="${i.filename}">${i.filename}</li>`)
    .join("");
  archiveList.querySelectorAll("li[data-filename]").forEach((li) => {
    li.addEventListener("click", () => openArchiveItem(li.dataset.filename));
  });
}

async function openArchiveItem(filename) {
  const res = await fetch(`/api/newsletters/${encodeURIComponent(filename)}`);
  const data = await res.json();
  if (!data.ok) {
    alert(data.message || "불러오기에 실패했습니다.");
    return;
  }
  previewBox.innerHTML = data.html;
  charCount.textContent = `${data.content.length}자 · ${filename}`;
}

runBtn.addEventListener("click", runPipeline);
refreshListBtn.addEventListener("click", loadArchive);

fetchStatus();
loadArchive();
