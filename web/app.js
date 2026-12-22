import { PLATFORMS, ProbeCity3D } from "./scene3d.js";

const $ = (id) => document.getElementById(id);

const state = {
  view: "landing",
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
};

let city3d = null;
const hudCards = new Map();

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
  $("question-area").textContent = (item.area || "wrap up").replaceAll("_", " ").toUpperCase();
  $("suggested-question").textContent = item.question || "No more planned questions. Review the report or ask a follow-up.";
  $("suggested-reason").textContent = item.reason || "Planned question limit reached.";
  $("use-question").disabled = !item.question || state.pending;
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
  } catch (_e) {
    state.history = [];
  }
}

async function refreshOverview() {
  await loadHistory();
  $("ov-active").textContent = state.active ? state.candidateId : "Idle";
  $("ov-saved-count").textContent = String(state.history.length);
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
  const wrap = $("compare-results");
  if (state.history.length < 2) {
    wrap.innerHTML = '<p class="view-sub">Save at least two interviews to compare and rank them.</p>';
  }
}

async function loadHeuristics() {
  const data = await api("heuristics", null, "GET");
  const rows = (data.heuristics || []).map((h) => `<tr><td><code>${h.name}</code></td><td><strong>${h.value}</strong></td><td>${h.description}</td></tr>`).join("");
  $("heuristics-table-wrap").innerHTML = `<table class="table"><thead><tr><th>Constant</th><th>Value</th><th>Description</th></tr></thead><tbody>${rows}</tbody></table>`;
}

/* ================= 4. EVENT BINDINGS ================= */
function bindEvents() {
  $("cta-get-started").addEventListener("click", () => showView("setup"));
  $("cta-explore").addEventListener("click", () => showView("overview"));
  $("btn-back-3d").addEventListener("click", () => showView("landing"));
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
      toast(`Saved interview #${res.id} to Workspace DB.`);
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

  $("run-compare-btn").addEventListener("click", async () => {
    try {
      const res = await api("compare", {});
      const rows = (res.ranking || []).map((r, i) => `<tr><td>#${i + 1}</td><td><strong>${r.candidate}</strong></td><td>${r.reason}</td></tr>`).join("");
      $("compare-results").innerHTML = `<table class="table"><thead><tr><th>Rank</th><th>Candidate</th><th>Reason</th></tr></thead><tbody>${rows}</tbody></table>`;
    } catch (err) { toast(err.message); }
  });

  $("mic-button").addEventListener("click", () => {
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRec) return toast("Browser speech recognition unavailable. Type in the transcript box.");
    if (state.listening && state.recognition) {
      state.recognition.stop();
      return;
    }
    const rec = new SpeechRec();
    rec.continuous = false;
    rec.interimResults = false;
    rec.onstart = () => { state.listening = true; $("speech-state").textContent = "Listening..."; };
    rec.onend = () => { state.listening = false; $("speech-state").textContent = "Ready"; };
    rec.onresult = (ev) => {
      const txt = ev.results?.[0]?.[0]?.transcript || "";
      if (txt) $("turn-text").value = ($("turn-text").value + " " + txt).trim();
    };
    state.recognition = rec;
    rec.start();
  });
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
    }
  } catch (_e) {}
}

bindEvents();
init3D();
restoreStatus();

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
      const resp = await api('suggest');
      $('#pg-question-text').textContent = (resp.question || 'No question generated.').trim();
      liveBox.classList.remove('hidden');
      answerBox.classList.add('hidden');
      guidance.textContent = 'Question generated. Record candidate answer below.';
    } catch (err) {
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
      const fb = await api('record', { answer: text });
      // Update feedback UI
      feedbackPill.textContent = fb.assessment || 'Recorded';
      feedbackText.textContent = fb.details || '';
      // Add to client‑side transcript
      state.transcript.push({
        speaker: 'candidate',
        text,
        time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
      });
      renderTranscript();
      renderWorkspaceSide();
      // Clear the input and optionally move to the report view
      answerInput.value = '';
      showView('report');
    } catch (err) {
      toast(err.message);
    }
  });
}

bindPenguinEvents();
