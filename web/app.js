import { PLATFORMS, ProbeCity3D, ProbePenguin3D } from "./scene3d.js";

const $ = (id) => document.getElementById(id);

const state = {
  view: "overview",
  active: false,
  pending: false,
  candidateId: "Candidate",
  repoName: "",
  mode: "copilot",
  focus: "project",
  durationMinutes: 30,
  secondsLeft: 1800,
  timer: null,
  timerPaused: false,
  brief: null,
  github: null,
  transcript: [],
  notes: null,
  lastReport: null,
  history: [],
  selectedHistoryItem: null,
  recognition: null,
  listening: false,
  databaseReady: false,
  currentSuggestion: null,
};

let city3d = null;
const hudCards = new Map();
let cameraStream = null;
let mediaRecorder = null;
let recordingChunks = [];
let recordingBlobUrl = null;
let recordingClockTimer = null;
let recordingStartedAt = 0;

function toast(msg) {
  const el = $("toast");
  el.textContent = msg;
  el.classList.add("visible");
  clearTimeout(toast._t);
  toast._t = setTimeout(() => el.classList.remove("visible"), 3000);
}

async function api(path, body = null, method = "POST") {
  const opts = { method, headers: {} };
  if (method === "POST") {
    opts.headers["Content-Type"] = "application/json";
    opts.body = JSON.stringify(body || {});
  }
  const res = await fetch(`/api/${path}`, opts);
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || `Request failed (${res.status})`);
  return data;
}

/* ================= 1. 3D ECOSYSTEM & NAVIGATION ================= */
function buildHudCards() {
  const layer = $("hud-layer");
  layer.innerHTML = "";
  PLATFORMS.forEach((p, idx) => {
    const card = document.createElement("div");
    card.className = "hud-card";
    card.dataset.platform = p.id;
    // Fallback default positions if WebGL is unavailable
    const fallbackPos = [
      { left: "50%", top: "24%" },
      { left: "32%", top: "48%" },
      { left: "73%", top: "48%" },
      { left: "35%", top: "77%" },
      { left: "70%", top: "77%" },
    ][idx];
    card.style.left = fallbackPos.left;
    card.style.top = fallbackPos.top;

    card.innerHTML = `
      <div class="hud-card-head">
        <span class="hud-card-title">${p.title}</span>
        <span class="hud-card-arrow">↗</span>
      </div>
      <ul>${p.bullets.map((b) => `<li>${b}</li>`).join("")}</ul>
    `;
    card.addEventListener("mouseenter", () => city3d && city3d.highlightPlatform(p.id));
    card.addEventListener("mouseleave", () => city3d && city3d.highlightPlatform(null));
    card.addEventListener("click", () => navigateFromPlatform(p.id));
    layer.appendChild(card);
    hudCards.set(p.id, card);
  });
}

function navigateFromPlatform(id) {
  if (id === "workspace" && !state.active) {
    toast("Prepare a candidate first to enter the Live Interview Room.");
    showView("setup");
    return;
  }
  showView(id);
}

function showView(viewId) {
  state.view = viewId;
  const isLanding = viewId === "landing";
  $("landing-view").classList.toggle("hidden", !isLanding);
  $("app-shell").classList.toggle("hidden", isLanding);
  if (city3d) city3d.setPaused(!isLanding);

  if (isLanding) return;

  document.querySelectorAll(".app-view").forEach((el) => el.classList.add("hidden"));
  const target = $(`view-${viewId}`);
  if (target) target.classList.remove("hidden");

  document.querySelectorAll(".nav-item[data-view]").forEach((btn) => {
    btn.classList.toggle("is-active", btn.dataset.view === viewId);
  });

  document.body.dataset.currentView = viewId;
  if (viewId === "overview") refreshOverview();
  if (viewId === "candidates") loadHistory().then(renderCandidatesView);
  if (viewId === "evidence") renderEvidenceView();
  if (viewId === "history") loadHistory().then(renderHistoryView);
  if (viewId === "report") renderReportView();
  if (viewId === "compare") loadHistory().then(renderCompareView);
  if (viewId === "settings") loadHeuristics();
}

async function init3D() {
  buildHudCards();
  city3d = new ProbeCity3D($("city-canvas-wrap"), {
    onHover: (id) => {
      hudCards.forEach((card, pid) => card.classList.toggle("is-hovered", pid === id));
    },
    onSelect: (id) => navigateFromPlatform(id),
    onHudUpdate: (positions) => {
      for (const [id, pos] of Object.entries(positions)) {
        const card = hudCards.get(id);
        if (!card || !pos.visible) continue;
        card.style.left = `${Math.round(pos.x)}px`;
        card.style.top = `${Math.round(pos.y)}px`;
      }
    },
  });
  await city3d.init();
}

/* ================= 2. SESSION & LIVE INTERVIEW ================= */
function updateSessionChrome() {
  $("nav-workspace-btn").disabled = !state.active;
  $("status-dot").classList.toggle("live", state.active);
  $("session-status").textContent = state.active ? `LIVE · ${state.candidateId}` : "NO ACTIVE SESSION";
  $("session-clock").classList.toggle("hidden", !state.active);
  $("pause-session").classList.toggle("hidden", !state.active);
  $("save-session-btn").classList.toggle("hidden", !state.active);
  $("end-session").classList.toggle("hidden", !state.active);
}

function paintClock() {
  const m = String(Math.floor(state.secondsLeft / 60)).padStart(2, "0");
  const s = String(state.secondsLeft % 60).padStart(2, "0");
  $("session-clock").textContent = `${m}:${s}`;
}

function startTimer() {
  clearInterval(state.timer);
  state.secondsLeft = state.durationMinutes * 60;
  state.timerPaused = false;
  $("pause-session").textContent = "Pause";
  paintClock();
  state.timer = setInterval(() => {
    if (!state.timerPaused && state.secondsLeft > 0) {
      state.secondsLeft -= 1;
      paintClock();
    }
  }, 1000);
}

function renderSuggestion(item) {
  if (!item) return;
  state.currentSuggestion = item;
  $("question-area").textContent = (item.area || "wrap up").replaceAll("_", " ").toUpperCase();
  $("suggested-question").textContent = item.question || "No more planned questions. Review the report or ask a follow-up.";
  $("suggested-reason").textContent = item.reason || "Planned question limit reached.";
  $("use-question").disabled = !item.question || state.pending;
  if ($("ov-assistant-context")) renderAssistantContext();
}

function renderTranscript() {
  const box = $("transcript");
  box.innerHTML = "";
  if (!state.transcript.length) {
    box.innerHTML = '<p class="view-sub">No turns recorded yet. Mark the suggested question as asked or type below.</p>';
  } else {
    for (const t of state.transcript) {
      const div = document.createElement("div");
      div.className = `utterance ${t.speaker}`;
      div.innerHTML = `<div class="utterance-meta"><span>${t.speaker.toUpperCase()}</span><span>${t.time || ""}</span></div>`;
      const p = document.createElement("p");
      p.textContent = t.text;
      div.appendChild(p);
      box.appendChild(div);
    }
    box.scrollTop = box.scrollHeight;
  }
  const qCount = state.transcript.filter((t) => t.speaker === "interviewer").length;
  const aCount = state.transcript.filter((t) => t.speaker === "candidate").length;
  const cCount = (state.brief?.projects || []).reduce((n, p) => n + (p.claims?.length || 0), 0);
  $("snap-q").textContent = qCount;
  $("snap-a").textContent = aCount;
  $("snap-c").textContent = cCount;
  renderCommandCenter();
}

function renderWorkspaceSide() {
  $("ws-candidate-title").textContent = `${state.candidateId} — Live Session`;
  $("ws-cand-name").textContent = state.candidateId;
  $("ws-mode-pill").textContent = state.mode === "ai_only" ? "AI GUIDED" : "HUMAN LED";
  $("ws-focus-label").textContent = `${state.focus.replaceAll("_", " ")} · ${state.repoName}`;
  $("ws-brief-summary").textContent = state.brief?.summary || "";

  const gh = state.github;
  $("ws-github-box").innerHTML = gh && gh.available
    ? `<strong>${gh.full_name || "GitHub Repo"}</strong><br>Stars: ${gh.stars ?? 0} · Forks: ${gh.forks ?? 0}`
    : (gh?.reason || "No public GitHub repository supplied.");

  const list = $("ws-evidence-list");
  list.innerHTML = "";
  for (const proj of state.brief?.projects || []) {
    for (const c of proj.claims || []) {
      const code = (c.evidence || []).find((e) => e.type === "code");
      const item = document.createElement("div");
      item.className = "evidence-item";
      item.innerHTML = `<div>${c.claim}</div><div style="margin-top:4px;"><span class="pill ${c.status === "verified" ? "" : "warn"}">${c.status.toUpperCase()}</span> ${code ? `<code>${code.path}:${code.start_line}</code>` : ""}</div>`;
      list.appendChild(item);
    }
    for (const st of proj.statements || []) {
      const item = document.createElement("div");
      item.className = "evidence-item";
      item.textContent = st.text;
      list.appendChild(item);
    }
  }
  for (const n of state.notes?.verified || []) {
    const item = document.createElement("div");
    item.className = "evidence-item";
    item.innerHTML = `<span class="pill">NOTE</span> ${n.text}`;
    list.appendChild(item);
  }
}

/* ================= 3. VIEWS RENDERERS ================= */
async function loadHistory() {
  try {
    const data = await api("history", null, "GET");
    state.history = data.items || [];
    state.databaseReady = true;
  } catch (_e) {
    state.history = [];
    state.databaseReady = false;
  }
}

async function refreshOverview() {
  await loadHistory();
  renderCommandCenter();
}

function renderCandidatesView() {
  const wrap = $("candidates-list");
  if (!state.history.length) {
    wrap.innerHTML = '<p class="view-sub">No saved candidates yet. Prepare an interview and click "Save to DB".</p>';
    return;
  }
  wrap.innerHTML = "";
  state.history.forEach((item) => {
    const row = document.createElement("div");
    row.className = "evidence-item";
    row.style.cursor = "pointer";
    row.innerHTML = `<strong>${item.candidate_id}</strong> <span class="pill">${item.verdict}</span><div class="view-sub">${item.repo_name} · ${item.created_at}</div>`;
    row.addEventListener("click", () => {
      state.selectedHistoryItem = item;
      const claims = (item.brief?.projects || []).flatMap((p) => p.claims || []);
      $("candidate-profile-detail").innerHTML = `
        <h4>${item.candidate_id} (${item.repo_name})</h4>
        <p class="view-sub">${item.brief?.summary || ""}</p>
        <p><strong>Verdict:</strong> <span class="pill">${item.verdict}</span></p>
        <h5>Extracted Claims (${claims.length})</h5>
        ${claims.map((c) => `<div class="evidence-item">${c.claim} <span class="pill">${c.status}</span></div>`).join("") || "<p class='view-sub'>None</p>"}
        <button class="btn btn-primary btn-sm" id="prof-open-report" type="button">View Full Report →</button>
      `;
      $("prof-open-report").addEventListener("click", () => {
        state.lastReport = item.report;
        showView("report");
      });
    });
    wrap.appendChild(row);
  });
}

function renderEvidenceView() {
  const claimsWrap = $("ev-claims-list");
  const factsWrap = $("ev-repo-facts");
  const brief = state.brief || state.selectedHistoryItem?.brief;
  const gh = state.github || state.selectedHistoryItem?.github;

  if (!brief) {
    claimsWrap.innerHTML = '<p class="view-sub">Start an interview or select a saved candidate to inspect evidence.</p>';
    factsWrap.innerHTML = '<p class="view-sub">No repository facts loaded.</p>';
    return;
  }
  claimsWrap.innerHTML = "";
  factsWrap.innerHTML = "";
  for (const proj of brief.projects || []) {
    for (const c of proj.claims || []) {
      const code = (c.evidence || []).find((e) => e.type === "code");
      const div = document.createElement("div");
      div.className = "evidence-item";
      div.innerHTML = `<div>${c.claim}</div><div style="margin-top:6px;"><span class="pill">${c.status}</span> ${code ? `<code>${code.repo}/${code.path}:${code.start_line}</code>` : ""}</div>`;
      claimsWrap.appendChild(div);
    }
    for (const st of proj.statements || []) {
      const div = document.createElement("div");
      div.className = "evidence-item";
      div.textContent = st.text;
      factsWrap.appendChild(div);
    }
  }
  if (gh && gh.available) {
    const div = document.createElement("div");
    div.className = "evidence-item";
    div.innerHTML = `<strong>GitHub Public API:</strong> ${gh.full_name} · ★ ${gh.stars ?? 0} · Language: ${gh.language || "N/A"}`;
    factsWrap.appendChild(div);
  }
}

function renderHistoryView() {
  const wrap = $("history-table-wrap");
  if (!state.history.length) {
    wrap.innerHTML = '<p class="view-sub">No saved interviews in workspace database.</p>';
    return;
  }
  const rows = state.history.map((it) => `
    <tr>
      <td><strong>${it.candidate_id}</strong></td>
      <td>${it.repo_name}</td>
      <td>${it.mode}</td>
      <td><span class="pill">${it.verdict}</span></td>
      <td>${it.created_at}</td>
      <td>
        <button class="btn btn-secondary btn-sm" data-open-rep="${it.id}">Report</button>
        <button class="btn btn-ghost btn-sm" data-del-rep="${it.id}">Delete</button>
      </td>
    </tr>
  `).join("");
  wrap.innerHTML = `<table class="table"><thead><tr><th>Candidate</th><th>Repo</th><th>Mode</th><th>Verdict</th><th>Saved</th><th>Actions</th></tr></thead><tbody>${rows}</tbody></table>`;
  wrap.querySelectorAll("[data-open-rep]").forEach((b) => {
    b.addEventListener("click", () => {
      const found = state.history.find((x) => x.id === Number(b.dataset.openRep));
      if (found) { state.lastReport = found.report; showView("report"); }
    });
  });
  wrap.querySelectorAll("[data-del-rep]").forEach((b) => {
    b.addEventListener("click", async () => {
      await api("delete-session", { id: Number(b.dataset.delRep) });
      toast("Session deleted.");
      await loadHistory();
      renderHistoryView();
    });
  });
}

async function renderReportView() {
  const wrap = $("report-container");
  if (state.active) {
    try { state.lastReport = await api("report"); } catch (_e) {}
  }
  const r = state.lastReport;
  if (!r) {
    wrap.innerHTML = '<p class="view-sub">No report available yet. Start an interview or pick one from History.</p>';
    return;
  }
  const skills = Object.entries(r.skills || {}).map(([k, v]) => `<li><strong>${k}:</strong> Level ${v.level ?? "Not assessed"}</li>`).join("");
  const fits = (r.job_fit || []).map((f) => `<li>${f.requirement} — <strong>Level ${f.level ?? "Not assessed"}</strong></li>`).join("");
  const heur = (r.heuristics || []).map((h) => `<tr><td>${h.name}</td><td>${h.threshold}</td><td>${h.verdict}</td><td><code>${h.source}</code></td></tr>`).join("");
  wrap.innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">
      <h3>Verdict: <span class="pill dark">${r.verdict}</span></h3>
    </div>
    <p>${r.summary || ""}</p>
    <div class="grid-2" style="margin:16px 0;">
      <div class="card"><h4>Skills</h4><ul>${skills}</ul></div>
      <div class="card"><h4>Job Fit</h4><ul>${fits || "<li>No requirements parsed</li>"}</ul></div>
    </div>
    <h4>Disclosed Heuristics</h4>
    <table class="table"><thead><tr><th>Heuristic</th><th>Threshold</th><th>Meaning</th><th>Source</th></tr></thead><tbody>${heur}</tbody></table>
  `;
}

function renderCompareView() {
  const selector = $("compare-role");
  const wrap = $("compare-results");
  if (!selector || !wrap) return;
  const groups = new Map();
  for (const item of state.history) {
    const raw = String(item.job_description || "").trim();
    const key = raw.replace(/\s+/g, " ").toLocaleLowerCase();
    if (!key) continue;
    if (!groups.has(key)) groups.set(key, { job: raw, items: [] });
    groups.get(key).items.push(item);
  }
  for (const group of groups.values()) {
    const latestByCandidate = new Map();
    group.items.forEach((item) => {
      const key = String(item.candidate_id || "Candidate").trim().toLocaleLowerCase();
      if (!latestByCandidate.has(key)) latestByCandidate.set(key, item);
    });
    group.items = [...latestByCandidate.values()];
  }
  const eligible = [...groups.values()].filter((group) => group.items.length >= 2);
  selector.replaceChildren();
  if (!eligible.length) {
    selector.disabled = true;
    const option = document.createElement("option");
    option.textContent = "No matching job descriptions yet";
    selector.append(option);
    wrap.textContent = "Save at least two interviews that use the same job description to compare candidates fairly.";
    return;
  }
  selector.disabled = false;
  eligible.forEach((group, index) => {
    const option = document.createElement("option");
    option.value = String(index);
    const roles = [...new Set(group.items.map((item) => item.focus || "general"))];
    option.textContent = roles.join(", ") + " · " + group.items.length + " saved interviews";
    selector.append(option);
  });
  selector._groups = eligible;
  renderCompareSelection();
}
function renderCompareSelection() {
  const selector = $("compare-role");
  const list = $("compare-candidates");
  if (!selector || !list || !selector._groups) return;
  const group = selector._groups[Number(selector.value)] || selector._groups[0];
  list.replaceChildren();
  for (const item of group.items) {
    const label = document.createElement("label");
    label.className = "compare-choice";
    const input = document.createElement("input");
    input.type = "checkbox";
    input.value = String(item.id);
    input.checked = true;
    const detail = document.createElement("span");
    const name = document.createElement("strong");
    name.textContent = item.candidate_id || "Candidate";
    const meta = document.createElement("small");
    meta.textContent = (item.repo_name || "Repository") + " · " + (item.created_at || "") + " · " + (item.verdict || "Inconclusive");
    detail.append(name, meta);
    label.append(input, detail);
    list.append(label);
  }
  wrapClear($("compare-results"), "Select two or more interviews, then compare the evidence-backed reports.");
}
function wrapClear(element, content) {
  element.replaceChildren();
  element.textContent = content;
}
function setHealthState(id, label, kind = "ready") {
  const el = $(id);
  if (!el) return;
  el.textContent = label;
  el.classList.toggle("is-warning", kind === "warning");
  el.classList.toggle("is-muted", kind === "muted");
}
function setNetworkNode(id, label, kind) {
  const node = document.querySelector('[data-network-node="' + id + '"]');
  if (!node) return;
  node.classList.remove("is-ready", "is-active", "is-done");
  if (kind) node.classList.add("is-" + kind);
  const status = node.querySelector("em");
  if (status) status.textContent = label;
}
function renderCommandCenter() {
  const items = state.history || [];
  const uniqueCandidates = new Set(items.map((item) => String(item.candidate_id || "Candidate").trim().toLocaleLowerCase()));
  const reports = items.filter((item) => item.report && typeof item.report === "object").length;
  $("ov-candidate-count").textContent = String(uniqueCandidates.size);
  $("ov-session-count").textContent = String(items.length);
  $("ov-active-count").textContent = state.active ? "1" : "0";
  $("ov-report-count").textContent = String(reports);
  setHealthState("sys-backend", state.databaseReady ? "Online" : "Unavailable", state.databaseReady ? "ready" : "warning");
  setHealthState("sys-database", state.databaseReady ? "Connected" : "Unavailable", state.databaseReady ? "ready" : "warning");
  setHealthState("sys-engine", "Deterministic", "ready");
  const hasBrief = !!(state.brief || state.selectedHistoryItem?.brief);
  setHealthState("sys-repository", hasBrief ? "Reviewed" : "Ready when supplied", hasBrief ? "ready" : "muted");
  const speechSupported = !!(window.SpeechRecognition || window.webkitSpeechRecognition);
  setHealthState("sys-speech", speechSupported ? "Browser ready" : "Unavailable", speechSupported ? "ready" : "muted");
  const recordingSupported = !!window.MediaRecorder;
  setHealthState("sys-recording", recordingSupported ? "Browser ready" : "Unavailable", recordingSupported ? "ready" : "muted");
  $("ov-health-summary").textContent = state.databaseReady ? "Operational" : "Check service";
  const action = $("ov-next-action");
  const actionButton = $("ov-action-button");
  if (state.active && state.pending) {
    action.textContent = "A question is recorded. Capture the candidate response in the live transcript.";
    actionButton.textContent = "Open live interview →";
    actionButton.onclick = () => showView("workspace");
  } else if (state.active) {
    action.textContent = "Interview is active. Review the next planned question and available project evidence.";
    actionButton.textContent = "Continue interview →";
    actionButton.onclick = () => showView("workspace");
  } else if (items.length) {
    action.textContent = "Review a saved candidate or prepare another interview.";
    actionButton.textContent = "Open candidate records →";
    actionButton.onclick = () => showView("candidates");
  } else {
    action.textContent = "Prepare a candidate to start an evidence review.";
    actionButton.textContent = "Prepare interview →";
    actionButton.onclick = () => showView("setup");
  }

  const hasCandidate = !!state.active || !!state.brief || !!state.selectedHistoryItem;
  setNetworkNode("resume", hasCandidate ? "Context available" : "Waiting for input", hasCandidate ? "ready" : "");
  const hasRepo = !!(state.brief?.projects || state.selectedHistoryItem?.brief?.projects)?.some((project) => project.repo);
  setNetworkNode("project", hasRepo ? "Repository inspected" : "Local clone required", hasRepo ? "ready" : "");
  const hasClaims = !!(state.brief?.projects || state.selectedHistoryItem?.brief?.projects)?.some((project) => project.claims?.length);
  setNetworkNode("skills", hasClaims ? "Requirements mapped" : "Waiting for resume", hasClaims ? "ready" : "");
  setNetworkNode("git", hasRepo ? "History checked" : "Available after setup", hasRepo ? "ready" : "");
  setNetworkNode("questions", state.active ? "Question plan ready" : "Available after setup", state.active ? (state.pending ? "active" : "ready") : "");
  setNetworkNode("interview", state.active ? (state.pending ? "Awaiting response" : "Session in progress") : "No active session", state.active ? "active" : "");
  setNetworkNode("analysis", reports ? "Saved assessments" : (state.active ? "Provisional only" : "No saved assessment"), reports ? "done" : (state.active ? "active" : ""));
  setNetworkNode("report", reports ? reports + " report(s) saved" : (state.active ? "Ready to review" : "No saved reports"), reports ? "done" : (state.active ? "ready" : ""));
  const network = $("intelligence-network");
  network.classList.toggle("has-active", state.active);
  const live = $("network-live-pill");
  live.classList.toggle("is-active", state.active);
  live.querySelector("span").textContent = state.active ? "Interview in progress" : (items.length ? "Saved workspace data" : "Awaiting candidate");

  renderAssistantContext();
  renderActivityChart(items);
  renderRecentCandidates(items);
}
function renderAssistantContext() {
  const brief = state.brief || state.selectedHistoryItem?.brief || null;
  const unresolved = (brief?.projects || []).flatMap((project) => project.claims || []).filter((claim) => claim.status !== "verified");
  let status = "Idle", message = "Prepare a candidate to build an evidence brief and a focused interview plan.", focus = "No candidate selected", mood = "idle";
  if (state.listening) {
    status = "Listening";
    message = "Browser speech recognition is active. Review the recognized text before you submit the transcript.";
    mood = "listening";
  } else if (state.active && state.pending) {
    status = "Awaiting response";
    message = "The interviewer question is recorded. Add the candidate response to continue the evidence-linked transcript.";
    mood = "interview";
  } else if (state.active) {
    status = "Interview ready";
    const question = state.currentSuggestion?.question || $("suggested-question")?.textContent || "";
    message = question ? "Next planned question: " + question : "The interview is active. Review the evidence panel before asking a follow-up.";
    mood = "interview";
  } else if (brief) {
    status = "Evidence ready";
    focus = (state.candidateId || state.selectedHistoryItem?.candidate_id || "Candidate") + " · " + (state.focus || state.selectedHistoryItem?.focus || "project").replaceAll("_", " ");
    message = unresolved.length ? unresolved.length + " claim(s) are not established by the available source. Review them and ask a focused follow-up." : "Evidence brief loaded. Review the cited project facts before interpreting the candidate's claims.";
    mood = unresolved.length ? "thinking" : "success";
  } else if (state.history.length) {
    status = "History available";
    message = state.history.length + " saved interview(s) are available. Search or open a candidate record to review source-linked findings.";
    focus = "Saved candidate records";
  }
  $("ov-assistant-state").textContent = status;
  $("ov-assistant-state").classList.toggle("is-ready", status !== "Idle");
  $("ov-assistant-state").classList.toggle("is-thinking", mood === "thinking");
  $("ov-assistant-context").textContent = message;
  $("ov-assistant-focus").textContent = focus;
  setAssistantMood(mood);
  updateInterviewAssistant();
}
function updateInterviewAssistant() {
  const status = $("pg-status-line");
  const guidance = $("pg-guidance");
  const question = $("pg-question-text");
  if (status) {
    status.textContent = state.listening ? "Listening for the current speaker"
      : state.pending ? "Waiting for the candidate response"
      : state.active ? "Live interview · question support ready"
      : "Ready to guide the interview";
  }
  if (question) question.textContent = state.currentSuggestion?.question || "Prepare an interview to receive a question.";
  if (guidance) {
    if (state.pending) {
      guidance.textContent = "The interviewer question is logged. Let the candidate answer, then use the transcript box or the mic button. I’ll keep the current question and evidence available.";
    } else if (state.active && state.currentSuggestion?.question) {
      guidance.textContent = "Suggested next question: " + state.currentSuggestion.question + " Review the reason in the live room, then choose Mark as Asked when you use it.";
    } else if (state.active) {
      guidance.textContent = "The interview is active. Use Suggest Next to get the next question from the local interview plan.";
    } else {
      guidance.textContent = "Prepare an interview to receive contextual question suggestions and source-linked evidence.";
    }
  }
}
function setPenguinDrawerOpen(open) {
  const drawer = $("penguin-drawer");
  const toggle = $("penguin-toggle");
  if (!drawer || !toggle) return;
  drawer.classList.toggle("hidden", !open);
  toggle.setAttribute("aria-expanded", String(open));
}
function renderActivityChart(items) {
  const target = $("ov-week-chart");
  if (!target) return;
  target.replaceChildren();
  const days = [];
  const today = new Date();
  for (let offset = 6; offset >= 0; offset -= 1) {
    const date = new Date(today.getFullYear(), today.getMonth(), today.getDate() - offset);
    const next = new Date(date.getFullYear(), date.getMonth(), date.getDate() + 1);
    const count = items.filter((item) => {
      const stamp = new Date(item.created_at);
      return !Number.isNaN(stamp.valueOf()) && stamp >= date && stamp < next;
    }).length;
    days.push({ date, count });
  }
  const max = Math.max(1, ...days.map((day) => day.count));
  days.forEach((day) => {
    const group = document.createElement("div");
    group.className = "activity-bar-group";
    const value = document.createElement("strong");
    value.textContent = String(day.count);
    const bar = document.createElement("span");
    bar.className = "activity-bar";
    bar.style.height = Math.max(2, day.count ? (day.count / max) * 62 : 2) + "px";
    bar.title = day.count + " saved interview(s)";
    const label = document.createElement("small");
    label.textContent = day.date.toLocaleDateString(undefined, { weekday: "short" });
    group.append(value, bar, label);
    target.append(group);
  });
}
function renderRecentCandidates(items) {
  const target = $("ov-recent-list");
  target.replaceChildren();
  if (!items.length) {
    const empty = document.createElement("p");
    empty.className = "panel-caption";
    empty.textContent = "Saved interview history will appear here.";
    target.append(empty);
    return;
  }
  items.slice(0, 4).forEach((item) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "recent-entry";
    const main = document.createElement("span");
    const name = document.createElement("strong");
    name.textContent = item.candidate_id || "Candidate";
    const meta = document.createElement("small");
    meta.textContent = (item.repo_name || "Repository") + " · " + new Date(item.created_at).toLocaleDateString();
    main.append(name, meta);
    const verdict = document.createElement("b");
    verdict.textContent = item.verdict || "Inconclusive";
    button.append(main, verdict);
    button.addEventListener("click", () => {
      state.selectedHistoryItem = item;
      state.lastReport = item.report || null;
      state.brief = item.brief || null;
      state.candidateId = item.candidate_id || "Candidate";
      state.focus = item.focus || "project";
      showView("candidates");
    });
    target.append(button);
  });
}
function renderGlobalSearch() {
  const input = $("global-search");
  const results = $("global-search-results");
  if (!input || !results) return;
  const query = input.value.trim().toLocaleLowerCase();
  results.replaceChildren();
  if (!query) {
    results.classList.add("hidden");
    return;
  }
  const matches = state.history.filter((item) => [item.candidate_id, item.repo_name, item.focus, item.job_description].some((value) => String(value || "").toLocaleLowerCase().includes(query))).slice(0, 8);
  results.classList.remove("hidden");
  if (!matches.length) {
    const empty = document.createElement("div");
    empty.className = "global-search-result";
    empty.textContent = "No saved interviews match this search.";
    results.append(empty);
    return;
  }
  matches.forEach((item) => {
    const result = document.createElement("button");
    result.type = "button";
    result.className = "global-search-result";
    result.setAttribute("role", "option");
    const name = document.createElement("strong");
    name.textContent = item.candidate_id || "Candidate";
    const meta = document.createElement("small");
    meta.textContent = (item.repo_name || "Repository") + " · " + (item.focus || "Interview");
    result.append(name, meta);
    result.addEventListener("click", () => {
      state.selectedHistoryItem = item;
      state.lastReport = item.report || null;
      state.brief = item.brief || null;
      state.candidateId = item.candidate_id || "Candidate";
      state.focus = item.focus || "project";
      $("global-search-results").classList.add("hidden");
      showView("report");
    });
    results.append(result);
  });
}
function bindCommandCenterEvents() {
  document.querySelectorAll("[data-network-view]").forEach((button) => {
    button.addEventListener("click", () => {
      const view = button.dataset.networkView;
      if (view === "workspace" && !state.active) {
        toast("Prepare a candidate first to enter the live interview.");
        showView("setup");
        return;
      }
      showView(view);
    });
  });
  $("global-search").addEventListener("input", renderGlobalSearch);
  $("global-search").addEventListener("focus", renderGlobalSearch);
  document.addEventListener("click", (event) => {
    if (!event.target.closest(".global-search-wrap")) $("global-search-results").classList.add("hidden");
  });
  $("ov-assistant-start").addEventListener("click", () => showView("setup"));
  $("ov-assistant-evidence").addEventListener("click", () => showView("evidence"));
  $("ov-assistant-question").addEventListener("click", async () => {
    if (!state.active) {
      toast("Prepare and start an interview before requesting its next question.");
      showView("setup");
      return;
    }
    setAssistantMood("thinking");
    try {
      const item = await api("suggest");
      renderSuggestion(item);
      $("ov-assistant-context").textContent = item.question ? item.question : "The question plan is complete. Review the report or follow up on unresolved evidence.";
      setAssistantMood("success");
      toast(item.reason || "Question suggestion loaded from the current interview plan.");
    } catch (error) {
      setAssistantMood("warning");
      toast(error.message);
    } finally {
      renderAssistantContext();
    }
  });
}

async function loadHeuristics() {
  const data = await api("heuristics", null, "GET");
  const rows = (data.heuristics || []).map((h) => `<tr><td><code>${h.name}</code></td><td><strong>${h.value}</strong></td><td>${h.description}</td></tr>`).join("");
  $("heuristics-table-wrap").innerHTML = `<table class="table"><thead><tr><th>Constant</th><th>Value</th><th>Description</th></tr></thead><tbody>${rows}</tbody></table>`;
}

/* ================= 4. EVENT BINDINGS ================= */
let penguinScenes = [];
function setAssistantMood(mood) {
  const states = new Set(["idle", "listening", "thinking", "speaking", "success", "warning", "interview"]);
  const next = states.has(mood) ? mood : "idle";
  document.body.dataset.penguinState = next;
  penguinScenes.forEach((scene) => scene.setState(next));
  const fallback = document.querySelector(".penguin-main-fallback");
  if (fallback) fallback.dataset.state = next;
}
async function initPenguins() {
  const canvases = [...document.querySelectorAll("#penguin-main-canvas, #penguin-launcher-canvas")];
  for (const canvas of canvases) {
    const scene = new ProbePenguin3D(canvas);
    penguinScenes.push(scene);
    try {
      const ready = await scene.init();
      if (ready) canvas.closest(".penguin-agent")?.classList.add("has-penguin-webgl");
      if (ready && canvas.id === "penguin-main-canvas") $("view-overview").classList.add("has-penguin-webgl");
    } catch (_error) {
      canvas.classList.add("hidden");
    }
  }
  setAssistantMood(document.body.dataset.penguinState || "idle");
}

function bindEvents() {
  bindCommandCenterEvents();
  $("cta-get-started").addEventListener("click", () => showView("setup"));
  $("cta-explore").addEventListener("click", () => showView("overview"));
  $("btn-back-3d").addEventListener("click", () => showView("overview"));
  $("nav-3d-city").addEventListener("click", () => showView("landing"));

  document.querySelectorAll(".nav-item[data-view]").forEach((btn) => {
    btn.addEventListener("click", () => showView(btn.dataset.view));
  });
  document.querySelectorAll("[data-goto]").forEach((btn) => {
    btn.addEventListener("click", () => showView(btn.dataset.goto));
  });

  $("resume-file").addEventListener("change", async (e) => {
    const file = e.target.files?.[0];
    if (file) $("resume").value = await file.text();
  });

  $("setup-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const payload = {
        candidate_id: $("candidate-id").value,
        mode: $("interview-mode").value,
        focus: $("interview-focus").value,
        duration_minutes: Number($("interview-duration").value),
        resume: $("resume").value,
        job: $("job").value,
        repo_name: $("repo-name").value,
        repo_path: $("repo-path").value,
        build_output: $("build-output").value,
        repo_url: $("repo-url").value,
        github_login: $("github-login").value,
      };
      const data = await api("start", payload);
      state.active = true;
      state.pending = false;
      state.candidateId = data.candidate_id;
      state.repoName = payload.repo_name;
      state.mode = data.mode;
      state.focus = data.focus;
      state.durationMinutes = data.duration_minutes;
      state.brief = data.brief;
      state.github = data.github;
      state.transcript = [];
      updateSessionChrome();
      startTimer();
      renderSuggestion(data.suggestion);
      renderTranscript();
      renderWorkspaceSide();
      showView("workspace");
      setPenguinDrawerOpen(true);
      renderAssistantContext();
      toast("Evidence brief ready. Live interview started.");
    } catch (err) {
      toast(err.message);
    }
  });

  $("suggest-next").addEventListener("click", async () => {
    try { renderSuggestion(await api("suggest")); } catch (err) { toast(err.message); }
  });

  $("use-question").addEventListener("click", async () => {
    const q = $("suggested-question").textContent.trim();
    if (!q) return;
    try {
      await api("asked", { question: q });
      state.pending = true;
      state.transcript.push({ speaker: "interviewer", text: q, time: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) });
      $("speaker").value = "candidate";
      $("use-question").disabled = true;
      renderTranscript();
    } catch (err) {
      toast(err.message);
    }
  });

  $("turn-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const text = $("turn-text").value.trim();
    if (!text) return;
    const speaker = $("speaker").value;
    try {
      if (speaker === "interviewer") {
        await api("asked", { question: text });
        state.pending = true;
        state.transcript.push({ speaker: "interviewer", text, time: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) });
        $("speaker").value = "candidate";
      } else {
        if (!state.pending) {
          toast("Record or mark a question as asked first.");
          return;
        }
        const fb = await api("record", { answer: text });
        state.pending = false;
        state.transcript.push({ speaker: "candidate", text, time: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) });
        state.notes = await api("notes");
        renderSuggestion(await api("suggest"));
        renderWorkspaceSide();
        toast(fb.assessment || "Answer recorded.");
      }
      $("turn-text").value = "";
      renderTranscript();
    } catch (err) {
      toast(err.message);
    }
  });

  $("refresh-notes").addEventListener("click", async () => {
    try {
      state.notes = await api("notes");
      renderWorkspaceSide();
      toast("Evidence notes refreshed.");
    } catch (err) { toast(err.message); }
  });

  $("save-notes").addEventListener("click", async () => {
    try {
      await api("session-note", { notes: $("private-notes").value });
      toast("Private notes saved.");
    } catch (err) { toast(err.message); }
  });

  const saveToDb = async () => {
    try {
      const res = await api("save-session");
      state.lastReport = res.report;
      await loadHistory();
      toast(`Saved interview #${res.id} to Workspace DB.`);
      if (state.view === "overview") renderCommandCenter();
    } catch (err) { toast(err.message); }
  };
  $("save-session-btn").addEventListener("click", saveToDb);
  $("ws-save-db").addEventListener("click", saveToDb);
  $("ws-view-report").addEventListener("click", () => showView("report"));

  $("pause-session").addEventListener("click", () => {
    state.timerPaused = !state.timerPaused;
    $("pause-session").textContent = state.timerPaused ? "Resume" : "Pause";
  });

  $("end-session").addEventListener("click", async () => {
    try {
      await api("stop");
      clearInterval(state.timer);
      state.active = false;
      state.pending = false;
      updateSessionChrome();
      showView("overview");
      toast("Session ended.");
    } catch (err) { toast(err.message); }
  });

  $("download-report").addEventListener("click", () => {
    if (!state.lastReport) return toast("No report to download.");
    const blob = new Blob([JSON.stringify(state.lastReport, null, 2)], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `${state.candidateId.replace(/\s+/g, "-").toLowerCase()}-report.json`;
    a.click();
  });

  $("compare-role").addEventListener("change", renderCompareSelection);
  $("run-compare-btn").addEventListener("click", async () => {
    const ids = [...$("compare-candidates").querySelectorAll("input:checked")].map((input) => Number(input.value));
    if (ids.length < 2) return toast("Select at least two interviews with the same job description.");
    try {
      const res = await api("compare", { ids });
      const wrap = $("compare-results");
      wrap.replaceChildren();
      const note = document.createElement("p");
      note.className = "comparison-method-note";
      note.textContent = "Ordered by the existing deterministic evidence method. Review each cited report and make the final decision yourself.";
      wrap.append(note);
      const table = document.createElement("table");
      table.className = "table";
      table.innerHTML = "<thead><tr><th>Order</th><th>Candidate</th><th>Evidence summary</th></tr></thead><tbody></tbody>";
      const body = table.querySelector("tbody");
      (res.ranking || []).forEach((row, index) => {
        const tr = document.createElement("tr");
        const rank = document.createElement("td");
        rank.textContent = index === 0 ? "Strongest evidence-supported match" : "#" + (index + 1);
        const candidate = document.createElement("td");
        const name = document.createElement("strong");
        name.textContent = row.candidate || "Candidate";
        candidate.append(name);
        const reason = document.createElement("td");
        reason.textContent = row.reason || "Insufficient evidence for a comparative summary.";
        tr.append(rank, candidate, reason);
        body.append(tr);
      });
      wrap.append(table);
    } catch (err) { toast(err.message); }
  });

  $("mic-button").addEventListener("click", () => {
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRec) {
      $("speech-state").textContent = "Unavailable";
      return toast("This browser does not provide speech recognition. Type the transcript, or use Enable camera & mic below to record locally.");
    }
    if (state.listening && state.recognition) {
      state.recognition.stop();
      return;
    }
    try {
      const rec = new SpeechRec();
      rec.continuous = false;
      rec.interimResults = true;
      rec.lang = navigator.language || "en-US";
      rec.onstart = () => {
        state.listening = true;
        $("speech-state").textContent = "Listening…";
        $("mic-button").textContent = "Stop mic";
        $("mic-button").classList.add("is-listening");
        setAssistantMood("listening");
        renderCommandCenter();
      };
      rec.onresult = (ev) => {
        const txt = Array.from(ev.results || []).map((result) => result[0]?.transcript || "").join(" ").trim();
        if (txt) $("turn-text").value = txt;
      };
      rec.onerror = (ev) => {
        state.listening = false;
        state.recognition = null;
        const denied = ev.error === "not-allowed" || ev.error === "service-not-allowed";
        $("speech-state").textContent = denied ? "Mic permission blocked" : "Recognition error";
        $("mic-button").textContent = "◉ Mic";
        $("mic-button").classList.remove("is-listening");
        setAssistantMood("warning");
        toast(denied ? "Allow microphone access for 127.0.0.1 in your browser, then try Mic again." : "Speech recognition stopped. You can type the answer instead.");
        renderCommandCenter();
      };
      rec.onend = () => {
        state.listening = false;
        state.recognition = null;
        if ($("speech-state").textContent === "Listening…") $("speech-state").textContent = "Ready";
        $("mic-button").textContent = "◉ Mic";
        $("mic-button").classList.remove("is-listening");
        setAssistantMood(state.active ? "interview" : "idle");
        renderCommandCenter();
      };
      state.recognition = rec;
      $("speech-state").textContent = "Starting mic…";
      rec.start();
    } catch (_error) {
      state.listening = false;
      $("speech-state").textContent = "Mic unavailable";
      toast("The microphone could not start. Check browser microphone permissions or type the transcript.");
    }
  });

  bindRecordingControls();
}

function updateRecordingControls() {
  const consent = $("recording-consent");
  const previewButton = $("camera-preview-button");
  const startButton = $("recording-start-button");
  const stopButton = $("recording-stop-button");
  const cameraStopButton = $("camera-stop-button");
  const downloadButton = $("recording-download-button");
  if (!consent || !previewButton) return;
  const previewOn = !!cameraStream;
  const isRecording = mediaRecorder?.state === "recording";
  $("recording-status").classList.toggle("is-recording", isRecording);
  previewButton.disabled = previewOn || isRecording;
  startButton.disabled = !previewOn || !consent.checked || isRecording;
  stopButton.classList.toggle("hidden", !isRecording);
  cameraStopButton.classList.toggle("hidden", !previewOn);
  downloadButton.classList.toggle("hidden", !recordingBlobUrl);
}
function bindRecordingControls() {
  const consent = $("recording-consent");
  if (!consent) return;
  consent.addEventListener("change", updateRecordingControls);
  $("camera-preview-button").addEventListener("click", async () => {
    if (!navigator.mediaDevices?.getUserMedia) {
      $("recording-help").textContent = "Camera access is unavailable in this browser or page context. Open the local app at 127.0.0.1 and use a supported browser.";
      return toast("This browser cannot access a camera here.");
    }
    try {
      cameraStream = await navigator.mediaDevices.getUserMedia({ video: true, audio: true });
      const video = $("recording-preview");
      video.srcObject = cameraStream;
      video.classList.remove("hidden");
      $("recording-status").textContent = "Preview on · not recording";
      $("recording-help").textContent = "Preview is on. Recording begins only after consent is checked and you press Start recording.";
      updateRecordingControls();
    } catch (error) {
      cameraStream = null;
      const denied = error?.name === "NotAllowedError" || error?.name === "PermissionDeniedError";
      $("recording-help").textContent = denied
        ? "Camera or microphone permission was blocked. Allow both for 127.0.0.1 in browser site settings and retry."
        : "No camera and microphone stream is available. Check device connection and browser permissions.";
      toast(denied ? "Allow camera and microphone access for 127.0.0.1, then retry." : "Camera preview could not start.");
      updateRecordingControls();
    }
  });
  $("recording-start-button").addEventListener("click", () => {
    if (!cameraStream || !consent.checked) return;
    if (!window.MediaRecorder) return toast("This browser cannot record media. You can still use the transcript and microphone controls.");
    try {
      recordingChunks = [];
      if (recordingBlobUrl) URL.revokeObjectURL(recordingBlobUrl);
      recordingBlobUrl = null;
      const preferred = ["video/webm;codecs=vp9,opus", "video/webm;codecs=vp8,opus", "video/webm"];
      const mimeType = preferred.find((type) => MediaRecorder.isTypeSupported?.(type));
      mediaRecorder = new MediaRecorder(cameraStream, mimeType ? { mimeType } : undefined);
      mediaRecorder.ondataavailable = (event) => {
        if (event.data?.size) recordingChunks.push(event.data);
      };
      mediaRecorder.onerror = () => {
        $("recording-status").textContent = "Recording error";
        $("recording-help").textContent = "Recording stopped unexpectedly. Check browser permissions and device status.";
        toast("Browser recording stopped unexpectedly.");
      };
      mediaRecorder.onstop = () => {
        const type = mediaRecorder?.mimeType || "video/webm";
        const blob = new Blob(recordingChunks, { type });
        recordingBlobUrl = URL.createObjectURL(blob);
        $("recording-status").textContent = "Saved in browser";
        $("recording-help").textContent = "Recording is ready to download. It has not been uploaded or saved to the server.";
        clearInterval(recordingClockTimer);
        updateRecordingControls();
      };
      mediaRecorder.start(1000);
      recordingStartedAt = Date.now();
      $("recording-status").textContent = "Recording";
      $("recording-help").textContent = "Recording is held in this browser. Stop and download it before closing or refreshing the page.";
      recordingClockTimer = setInterval(() => {
        const elapsed = Math.floor((Date.now() - recordingStartedAt) / 1000);
        $("recording-clock").textContent = String(Math.floor(elapsed / 60)).padStart(2, "0") + ":" + String(elapsed % 60).padStart(2, "0");
      }, 500);
      setAssistantMood("listening");
      updateRecordingControls();
    } catch (_error) {
      toast("Could not start recording. Check that camera and microphone access are allowed.");
    }
  });
  $("recording-stop-button").addEventListener("click", () => {
    if (mediaRecorder?.state === "recording") mediaRecorder.stop();
    setAssistantMood(state.active ? "interview" : "idle");
    $("recording-status").textContent = "Finishing…";
    updateRecordingControls();
  });
  $("recording-download-button").addEventListener("click", () => {
    if (!recordingBlobUrl) return toast("No recording is ready to download.");
    const link = document.createElement("a");
    link.href = recordingBlobUrl;
    link.download = (state.candidateId || "probe-ai-interview").replace(/[^\w.-]+/g, "_") + "-interview.webm";
    link.click();
  });
  $("camera-stop-button").addEventListener("click", () => {
    if (mediaRecorder?.state === "recording") mediaRecorder.stop();
    cameraStream?.getTracks().forEach((track) => track.stop());
    cameraStream = null;
    $("recording-preview").srcObject = null;
    $("recording-preview").classList.add("hidden");
    $("recording-status").textContent = "Off";
    $("recording-help").textContent = "Camera and microphone are off.";
    setAssistantMood(state.active ? "interview" : "idle");
    updateRecordingControls();
  });
  updateRecordingControls();
}

async function restoreStatus() {
  try {
    const s = await api("status", null, "GET");
    if (s.active) {
      state.active = true;
      state.pending = !!s.pending;
      state.candidateId = s.candidate_id || "Candidate";
      state.repoName = s.repo_name || "repository";
      state.mode = s.mode || "copilot";
      state.focus = s.focus || "project";
      state.durationMinutes = Number(s.duration_minutes) || 30;
      state.brief = s.brief;
      state.github = s.github;
      state.transcript = s.transcript || [];
      $("private-notes").value = s.session_notes || "";
      updateSessionChrome();
      startTimer();
      renderSuggestion(s.suggestion);
      renderTranscript();
      renderWorkspaceSide();
      showView("workspace");
      setPenguinDrawerOpen(true);
      renderAssistantContext();
    }
  } catch (_e) {}
}

bindEvents();
showView("overview");
init3D();
initPenguins();
restoreStatus();
window.addEventListener("pagehide", () => {
  clearInterval(state.timer);
  city3d?.dispose();
  penguinScenes.forEach((scene) => scene.dispose());
  clearInterval(recordingClockTimer);
  cameraStream?.getTracks().forEach((track) => track.stop());
  if (recordingBlobUrl) URL.revokeObjectURL(recordingBlobUrl);
});

/* ================= 5. PENGUIN AI AGENT INTERACTIONS ================= */
function bindPenguinEvents() {
  const toggle = $('#penguin-toggle');
  const drawer = $('#penguin-drawer');
  const close = $('#pg-close');
  const guidance = $('#pg-guidance');
  const liveBox = $('#pg-live-box');
  const answerBox = $('#pg-answer-box');
  const answerInput = $('#pg-answer-input');
  const feedbackPill = $('#pg-feedback-pill');
  const feedbackText = $('#pg-feedback-text');

  const pgGuidanceDefault = 'Click below to extract candidate evidence, generate questions, or record answers.';

  function toggleDrawer() {
    const isOpen = drawer.classList.contains('hidden');
    drawer.classList.toggle('hidden', !isOpen);
    toggle.setAttribute('aria-expanded', !isOpen);
    if (isOpen) setAssistantMood(state.active ? "interview" : "idle");
  }

  toggle.addEventListener('click', toggleDrawer);
  close.addEventListener('click', toggleDrawer);

  // Step navigation buttons
  const stepMap = {
    'pg-goto-setup': 'setup',
    'pg-goto-evidence': 'evidence',
    'pg-goto-workspace': 'workspace',
    'pg-goto-report': 'report'
  };

  Object.entries(stepMap).forEach(([id, view]) => {
    $(id).addEventListener('click', () => {
      // Hide step-specific boxes
      liveBox.classList.add('hidden');
      answerBox.classList.add('hidden');
      guidance.textContent = pgGuidanceDefault;
      // Navigate to the corresponding view
      showView(view);
    });
  });

  // Quick-action menu links (Start Interview, Inspect Evidence, Live Room, Report)
  document.querySelectorAll('#penguin-menu .pg-menu-link').forEach((link) => {
    link.addEventListener('click', (e) => {
      e.preventDefault();
      showView(link.dataset.view);
      // If the user clicks Live Interview Room without an active session, remind them
      if (link.dataset.view === 'workspace' && !state.active) {
        toast('Prepare a candidate first to enter the Live Interview Room.');
      }
    });
  });
  // Menu close button
  const menuClose = $('#pg-menu-close');
  if (menuClose) {
    menuClose.addEventListener('click', () => {
      menuClose.closest('#penguin-menu').style.display = 'none';
    });
  }
  // Create Question button (shows the question engine)
  $('#pg-ask-menu').addEventListener('click', async () => {
    try {
      setAssistantMood("thinking");
      const resp = await api('suggest');
      $('#pg-question-text').textContent = (resp.question || 'No question generated.').trim();
      liveBox.classList.remove('hidden');
      answerBox.classList.add('hidden');
      guidance.textContent = 'Question generated from the active interview plan.';
      setAssistantMood("success");
    } catch (err) {
      setAssistantMood("warning");
      toast(err.message);
    }
  });
  // Next Suggestion button (same as Ask Question but without showing live box)
  $('#pg-next-q-menu').addEventListener('click', async () => {
    try {
      const resp = await api('suggest');
      $('#pg-question-text').textContent = (resp.question || 'No more questions.').trim();
    } catch (err) {
      toast(err.message);
    }
  });
  // Record Candidate Answer button (same as Analyze & Record)
  $('#pg-record-menu').addEventListener('click', async () => {
    $('#pg-record-btn').click();
  });

  // Ask Question → fetches a question from the API and shows it in the live box
  $('#pg-ask-btn').addEventListener('click', async () => {
    try {
      const resp = await api('suggest');
      const question = (resp.question || 'No question generated.').trim();
      $('#pg-question-text').textContent = question;
      liveBox.classList.remove('hidden');
      answerBox.classList.add('hidden');
      guidance.textContent = 'Question generated. Record candidate answer below.';
    } catch (err) {
      toast(err.message);
    }
  });

  // Next Suggestion → gets the next planned question
  $('#pg-next-q-btn').addEventListener('click', async () => {
    try {
      const resp = await api('suggest');
      $('#pg-question-text').textContent = (resp.question || 'No more questions.').trim();
    } catch (err) {
      toast(err.message);
    }
  });

  // Analyze & Record → sends the answer to the API, records it, and advances the flow
  $('#pg-record-btn').addEventListener('click', async () => {
    const text = answerInput.value.trim();
    if (!text) return toast('Please type or paste a candidate answer.');
    try {
      if (!state.pending) return toast("Record or mark a question as asked first.");
      setAssistantMood("thinking");
      const fb = await api("record", { answer: text });
      state.pending = false;
      // Update feedback UI
      feedbackPill.textContent = fb.assessment || 'Recorded';
      feedbackText.textContent = fb.details || '';
      // Add to client‑side transcript
      state.transcript.push({
        speaker: 'candidate',
        text,
        time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
      });
      renderSuggestion(await api("suggest"));
      renderTranscript();
      renderWorkspaceSide();
      renderCommandCenter();
      answerInput.value = "";
      guidance.textContent = fb.details || "Answer recorded. Review the provisional signal and source notes in the workspace.";
      setAssistantMood("success");
    } catch (err) {
      toast(err.message);
    }
  });
}

bindPenguinEvents();
