const $ = (id) => document.getElementById(id);
const state = { active: false, pending: false, turns: 0, transcript: [], githubFacts: null, lastReport: null, recognition: null, listening: false,
  mediaStream: null, recorder: null, recordingChunks: [], recordingBlob: null, recordingDownloaded: false, recordingStarted: 0, recordingTimer: null, recordingMime: "",
  candidateId: "Candidate", brief: null, mode: "copilot", focus: "project", durationMinutes: 30, secondsLeft: 1800, timer: null, timerPaused: false, sessionNotes: "" };

if (window.location.protocol === "file:") {
  $("launch-warning").classList.remove("hidden");
  $("setup").classList.add("hidden"); $("workspace").classList.add("hidden");
} else $("launch-warning").classList.add("hidden");

async function api(path, body, method = "POST") {
  let response;
  try {
    response = await fetch(`/api/${path}`, {
      method, headers: method === "POST" ? { "Content-Type": "application/json" } : {},
      ...(method === "POST" ? { body: JSON.stringify(body || {}) } : {})
    });
  } catch (_error) {
    throw new Error("The local interview service is unreachable. Start it with Open Interview Room.bat and retry.");
  }
  let data;
  try { data = await response.json(); }
  catch (_error) { throw new Error("The local service returned an unreadable response. Restart it and try again."); }
  if (!response.ok) throw new Error(data.error || "The local interview service could not complete that action.");
  return data;
}

function toast(message) {
  const box = $("toast"); box.textContent = message; box.classList.add("visible");
  clearTimeout(toast.timer); toast.timer = setTimeout(() => box.classList.remove("visible"), 2800);
}

function setLive(active) {
  state.active = active;
  document.body.classList.toggle("session-live", active);
  selectedMainSection = active ? "conversation" : "setup";
  $("session-status").textContent = active ? "SESSION LIVE · LOCAL" : "SESSION NOT STARTED";
  document.querySelector(".status-dot").classList.toggle("live", active);
  $("end-session").disabled = !active;
  $("top-candidate").classList.toggle("hidden", !active);
  $("setup").classList.toggle("hidden", active);
  $("workspace").classList.toggle("hidden", !active);
  $("session-clock").classList.toggle("hidden", !active);
  $("pause-session").classList.toggle("hidden", !active);
  setGuideAvailability();
  setMainNavAvailability();
}

function applySessionInfo(info) {
  state.candidateId = info.candidate_id || "Candidate"; state.mode = info.mode || "copilot";
  state.focus = info.focus || "project"; state.durationMinutes = Number(info.duration_minutes) || 30;
  state.sessionNotes = info.session_notes || ""; $("private-notes").value = state.sessionNotes;
  $("candidate-name").textContent = state.candidateId;
  $("top-candidate-name").textContent = state.candidateId;
  $("top-avatar").textContent = state.candidateId.trim().charAt(0).toUpperCase() || "C";
  $("top-candidate-focus").textContent = state.focus.replaceAll("_", " ") + " interview";
  $("avatar").textContent = state.candidateId.trim().charAt(0).toUpperCase() || "C";
  $("session-mode").textContent = state.mode === "ai_only" ? "AI GUIDED" : "HUMAN LED";
  $("session-focus").textContent = state.focus.replaceAll("_", " ").toUpperCase();
  $("speaker").value = state.mode === "ai_only" ? "candidate" : "interviewer";
}
function paintClock() {
  $("session-clock").textContent = `${String(Math.floor(state.secondsLeft / 60)).padStart(2, "0")}:${String(state.secondsLeft % 60).padStart(2, "0")}`;
  if (state.secondsLeft === 0) { clearInterval(state.timer); state.timer = null; $("session-clock").classList.add("time-expired"); $("pause-session").disabled = true; $("pause-session").textContent = "Time complete"; toast("Planned interview time is up. Review the report or end the session."); }
}
function startTimer() {
  clearInterval(state.timer); state.secondsLeft = state.durationMinutes * 60; state.timerPaused = false;
  $("pause-session").disabled = false; $("pause-session").textContent = "Pause timer"; $("session-clock").classList.remove("time-expired"); paintClock();
  state.timer = setInterval(() => { if (!state.timerPaused && state.secondsLeft > 0) { state.secondsLeft -= 1; paintClock(); } }, 1000);
}
$("pause-session").addEventListener("click", () => {
  state.timerPaused = !state.timerPaused; $("pause-session").textContent = state.timerPaused ? "Resume timer" : "Pause timer";
});

function updateSuggestion(item) {
  $("suggested-question").textContent = item.question || "No more planned questions. Review the report or ask a follow-up.";
  $("suggested-reason").textContent = item.reason || "The planned question limit has been reached.";
  $("question-area").textContent = (item.area || "wrap up").replaceAll("_", " ").toUpperCase();
  $("use-question").disabled = !item.question || state.pending;
}

function textNode(tag, className, text) {
  const node = document.createElement(tag); node.className = className; node.textContent = text; return node;
}

function addTranscript(speaker, text, savedTime = null) {
  if (!state.transcript.length) $("transcript").replaceChildren();
  const turn = { speaker, text, time: savedTime || new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) };
  state.transcript.push(turn);
  const item = document.createElement("article"); item.className = `utterance ${speaker}`;
  const meta = document.createElement("div"); meta.className = "utterance-meta";
  const who = document.createElement("strong"); who.textContent = speaker === "interviewer" ? "INTERVIEWER" : "CANDIDATE";
  meta.append(who, document.createTextNode(turn.time));
  item.append(meta, textNode("p", "utterance-text", text));
  $("transcript").append(item); $("transcript").scrollTop = $("transcript").scrollHeight;
  updateSessionSnapshot();
  return turn;
}

function clearTranscript() {
  state.transcript = []; state.turns = 0;
  $("turn-count").textContent = "0 turns";
  updateSessionSnapshot();
  $("transcript").innerHTML = '<div class="transcript-empty"><span>◌</span><b>Your conversation appears here</b><small>Choose the current speaker, then use the mic or type a turn below.</small></div>';
}

function restoreTranscript(turns) {
  clearTranscript();
  for (const turn of turns || []) addTranscript(turn.speaker, turn.text, turn.time);
  state.turns = (turns || []).filter((turn) => turn.speaker === "candidate").length;
  $("turn-count").textContent = `${state.turns} turn${state.turns === 1 ? "" : "s"}`;
}

function renderBrief(brief) {
  state.brief = brief;
  updateSessionSnapshot();
  const name = brief.projects?.[0]?.name || "Candidate";
  $("candidate-name").textContent = name;
  $("avatar").textContent = name.trim().charAt(0).toUpperCase() || "C";
  $("candidate-summary").textContent = brief.summary;
  $("evidence-summary").textContent = `${brief.projects?.length || 0} project(s) reviewed · ${brief.projects?.reduce((n, p) => n + (p.claims?.length || 0), 0) || 0} resume claim(s) checked against supplied repositories.`;
  const list = $("claims-list"); list.replaceChildren();
  for (const project of brief.projects || []) {
    for (const claim of project.claims || []) {
      const card = document.createElement("article"); card.className = "claim-card";
      card.append(textNode("p", "", claim.claim));
      const foot = document.createElement("div"); foot.className = "claim-bottom";
      const status = textNode("span", `claim-status ${claim.status}`, claim.status === "verified" ? "TEXT MATCH · REVIEW" : claim.status.toUpperCase());
      const evidence = claim.evidence?.find((item) => item.type === "code");
      const source = evidence ? `${evidence.path}:${evidence.start_line}` : "Resume source retained";
      foot.append(status, textNode("span", "claim-source", source)); card.append(foot); list.append(card);
    }
    for (const statement of project.statements || []) {
      const card = document.createElement("article"); card.className = "claim-card fact-card";
      card.append(textNode("p", "", statement.text));
      const types = [...new Set((statement.evidence || []).map((e) => e.type))].join(" · ") || "No source";
      card.append(textNode("div", "claim-source", `REPOSITORY FACT · ${types}`)); list.append(card);
    }
  }
  if (!list.children.length) list.append(textNode("p", "evidence-summary", "No project claims were found in the supplied resume text."));
}

function renderNotes(notes) {
  const list = $("claims-list");
  list.querySelectorAll(".interview-note").forEach((note) => note.remove());
  for (const note of notes.verified || []) {
    const card = document.createElement("article"); card.className = "claim-card interview-note";
    card.append(textNode("p", "", note.text));
    card.append(textNode("div", "claim-source", `INTERVIEW NOTE · ${(note.evidence || []).map((e) => e.type).join(" · ")}`));
    list.append(card);
  }
}

function renderGitHub(facts) {
  const card = $("github-facts"); card.replaceChildren();
  const source = $("github-source");
  if (!facts || !facts.available) {
    source.classList.add("hidden");
    card.append(textNode("p", "github-unavailable", facts?.reason || "No public repository data available."));
    return;
  }
  source.href = facts.source_url; source.classList.remove("hidden");
  const contributorTotal = facts.contributor_stats === "available" ? facts.total_contributor_commits
    : facts.contributor_stats === "processing" ? "Processing" : "Unavailable";
  const candidateCommits = facts.candidate_login_commits === null
    ? (facts.candidate_login ? "Not listed" : "No login supplied") : facts.candidate_login_commits;
  const rows = [
    ["Stars", facts.stars], ["Forks", facts.forks], ["Watchers", facts.watchers],
    ["Open issues + PRs", facts.open_issues_and_pull_requests], ["Contributor commits", contributorTotal],
    [facts.candidate_login ? `${facts.candidate_login} commits` : "Candidate login commits", candidateCommits]
  ];
  const grid = document.createElement("div"); grid.className = "github-metrics";
  for (const [label, value] of rows) {
    const metric = document.createElement("div"); metric.className = "github-metric";
    metric.append(textNode("span", "github-metric-label", label), textNode("strong", "github-metric-value", value === null ? "—" : String(value)));
    grid.append(metric);
  }
  card.append(grid);
  const meta = `${facts.language || "Language not set"} · default branch ${facts.default_branch || "unknown"} · pushed ${facts.last_push_at ? new Date(facts.last_push_at).toLocaleDateString() : "unknown"}`;
  card.append(textNode("p", "github-meta", meta));
  card.append(textNode("p", "github-meta", `Snapshot: ${facts.retrieved_at} · Contributor totals may be processing. Login match: ${facts.candidate_login_status}.`));
}

async function nextSuggestion() {
  if (!state.active || state.pending) return;
  updateSuggestion(await api("suggest"));
}
async function activateAiQuestion() {
  if (state.mode !== "ai_only" || state.pending) return;
  const question = $("suggested-question").textContent.trim();
  if (!question || question.startsWith("No more planned questions")) return;
  await api("asked", { question }); state.pending = true;
  addTranscript("interviewer", question); $("speaker").value = "candidate"; $("use-question").disabled = true;
  $("suggested-reason").textContent = "AI-guided mode · type or dictate your response below.";
}

$("setup-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const button = event.submitter || $("setup-form").querySelector('[type="submit"]'); button.disabled = true; button.textContent = "Preparing…";
  try {
    const result = await api("start", {
      candidate_id: $("candidate-id").value, mode: $("interview-mode").value,
      focus: $("interview-focus").value, duration_minutes: Number($("interview-duration").value),
      resume: $("resume").value, job: $("job").value,
      repo_name: $("repo-name").value, repo_path: $("repo-path").value,
      repo_url: $("repo-url").value, github_login: $("github-login").value,
      build_output: $("build-output").value
    });
    clearTranscript(); state.pending = false;
    renderBrief(result.brief); applySessionInfo(result); startTimer(); state.githubFacts = result.github; renderGitHub(result.github); updateSuggestion(result.suggestion); setLive(true);
    if (state.mode === "ai_only") await activateAiQuestion();
    toast("Evidence brief ready. Check the source notes as you interview.");
  } catch (error) { toast(error.message); }
  finally { button.disabled = false; button.innerHTML = 'Prepare interview <span>↗</span>'; }
});

$("use-question").addEventListener("click", async () => {
  const question = $("suggested-question").textContent.trim();
  if (!question) return;
  try {
    await api("asked", { question }); state.pending = true;
    addTranscript("interviewer", question); $("use-question").disabled = true;
    toast("Question saved. Switch speaker to Candidate to record the answer.");
  } catch (error) { toast(error.message); }
});

$("turn-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const text = $("turn-text").value.trim(); if (!text) return;
  const speaker = $("speaker").value;
  try {
    if (speaker === "interviewer") {
      if (state.pending) throw new Error("Record the candidate’s answer before adding another question.");
      await api("asked", { question: text }); state.pending = true;
      addTranscript(speaker, text); $("use-question").disabled = true; toast("Interviewer question saved. Switch speaker to Candidate for the answer.");
    } else {
      const feedback = await api("record", { answer: text }); state.pending = false;
      addTranscript(speaker, text); state.turns += 1; $("turn-count").textContent = `${state.turns} turn${state.turns === 1 ? "" : "s"}`;
      renderNotes(await api("notes"));
      toast(feedback.assessment || "Answer saved with its citation.");
      await nextSuggestion();
      if (state.mode === "ai_only") await activateAiQuestion();
    }
    $("turn-text").value = "";
  } catch (error) { toast(error.message); }
});

$("suggest-next").addEventListener("click", async () => {
  try { await nextSuggestion(); } catch (error) { toast(error.message); }
});

$("refresh-notes").addEventListener("click", async () => {
  try { renderNotes(await api("notes")); toast("Evidence notes refreshed."); } catch (error) { toast(error.message); }
});
$("save-notes").addEventListener("click", async () => {
  try {
    await api("session-note", { notes: $("private-notes").value }); state.sessionNotes = $("private-notes").value;
    $("notes-saved").textContent = "Saved locally"; toast("Private interviewer notes saved in this local session.");
  } catch (error) { toast(error.message); }
});
$("private-notes").addEventListener("input", () => { $("notes-saved").textContent = "Unsaved changes"; });

$("end-session").addEventListener("click", async () => {
  if (state.recorder?.state === "recording") { stopRecording(); toast("Recording stopped. Download it before ending the interview."); return; }
  if (state.recordingBlob?.size && !state.recordingDownloaded) { toast("Download the local recording before ending this interview."); return; }
  stopMic();
  try { await api("stop"); releaseMedia(); clearInterval(state.timer); state.timer = null; setLive(false); state.pending = false; state.githubFacts = null; clearTranscript(); toast("Session ended. The local session files were removed."); }
  catch (error) { toast(error.message); }
});

function speechConstructor() { return window.SpeechRecognition || window.webkitSpeechRecognition || null; }

function formatRecordingTime(seconds) {
  return `${String(Math.floor(seconds / 60)).padStart(2, "0")}:${String(seconds % 60).padStart(2, "0")}`;
}
function releaseMedia() {
  state.mediaStream?.getTracks().forEach((track) => track.stop()); state.mediaStream = null;
  $("camera-view").srcObject = null; $("camera-view").classList.add("hidden");
  $("camera-preview").textContent = "Enable camera preview";
}
async function getMedia(video, audio = true) {
  if (!navigator.mediaDevices?.getUserMedia) throw new Error("This browser does not support camera or microphone capture. Typed turns remain available.");
  try { return await navigator.mediaDevices.getUserMedia({ audio, video: video ? { width: { ideal: 1280 }, height: { ideal: 720 } } : false }); }
  catch (error) {
    const messages = { NotAllowedError: "Device permission was denied. Allow microphone/camera access in the browser, or continue with typed turns.",
      NotFoundError: "The requested microphone or camera was not found.", NotReadableError: "The microphone or camera is busy or unavailable." };
    throw new Error(messages[error.name] || `Could not open media device (${error.name || "unknown error"}).`);
  }
}
function stopRecording() {
  if (state.recorder?.state === "recording") state.recorder.stop();
  clearInterval(state.recordingTimer); state.recordingTimer = null;
  $("recording-state").textContent = "Finalizing local recording…";
  $("record-button").disabled = true;
}
$("camera-preview").addEventListener("click", async () => {
  if (state.mediaStream?.getVideoTracks().some((track) => track.readyState === "live")) { releaseMedia(); return; }
  try {
    state.mediaStream = await getMedia(true, false); $("camera-view").srcObject = state.mediaStream;
    $("camera-view").classList.remove("hidden"); $("camera-preview").textContent = "Turn camera off";
    toast("Camera preview is on. Video is not recording unless you start a recording.");
  } catch (error) { toast(error.message); }
});
$("record-button").addEventListener("click", async () => {
  if (state.recorder?.state === "recording") { stopRecording(); return; }
  if (!$("recording-consent").checked) { toast("Confirm both participants agreed before recording."); return; }
  if (!window.MediaRecorder) { toast("This browser does not support recording. Use typed turns or browser speech recognition."); return; }
  try {
    if (!state.mediaStream || !state.mediaStream.getAudioTracks().some((track) => track.readyState === "live")) {
      const cameraOn = Boolean(state.mediaStream?.getVideoTracks().some((track) => track.readyState === "live"));
      const oldVideo = cameraOn ? state.mediaStream.getVideoTracks() : [];
      const fresh = await getMedia(false, true);
      if (cameraOn) { oldVideo.forEach((track) => fresh.addTrack(track)); }
      state.mediaStream = fresh;
      if (cameraOn) $("camera-view").srcObject = fresh;
    }
    const hasVideo = state.mediaStream.getVideoTracks().some((track) => track.readyState === "live");
    const preferredTypes = hasVideo ? ["video/webm;codecs=vp9,opus", "video/webm;codecs=vp8,opus", "video/mp4"] : ["audio/webm;codecs=opus", "audio/mp4"];
    const mime = [...preferredTypes, "audio/webm;codecs=opus", "video/mp4"].find((type) => MediaRecorder.isTypeSupported(type));
    state.recordingMime = mime || ""; state.recordingChunks = []; state.recordingBlob = null; state.recordingDownloaded = false;
    state.recorder = new MediaRecorder(state.mediaStream, mime ? { mimeType: mime } : undefined);
    state.recorder.ondataavailable = (event) => { if (event.data?.size) state.recordingChunks.push(event.data); };
    state.recorder.onerror = () => { $("recording-state").textContent = "Recording error · check device access"; toast("The browser reported a recording error."); };
    state.recorder.onstop = () => {
      clearInterval(state.recordingTimer); state.recordingTimer = null;
      state.recordingBlob = new Blob(state.recordingChunks, { type: state.recordingMime || "application/octet-stream" });
      $("save-recording").disabled = !state.recordingBlob.size;
      $("recording-state").textContent = state.recordingBlob.size ? `Ready to download · ${(state.recordingBlob.size / 1048576).toFixed(1)} MB · local only` : "No media captured";
      $("record-button").disabled = false; $("record-button").textContent = "Start recording";
      $("camera-preview").disabled = false;
      releaseMedia();
    };
    state.recorder.start(1000); state.recordingStarted = Date.now();
    $("recording-state").textContent = "Recording · local browser only"; $("record-button").textContent = "Stop recording";
    $("camera-preview").disabled = true;
    $("save-recording").disabled = true;
    state.recordingTimer = setInterval(() => { $("recording-time").textContent = formatRecordingTime(Math.floor((Date.now() - state.recordingStarted) / 1000)); }, 500);
  } catch (error) { releaseMedia(); toast(error.message || "Could not start the recording."); }
});
$("save-recording").addEventListener("click", () => {
  if (!state.recordingBlob?.size) return;
  const url = URL.createObjectURL(state.recordingBlob); const link = document.createElement("a");
  const extension = state.recordingBlob.type.includes("mp4") ? "mp4" : "webm";
  link.href = url; link.download = `probe-ai-interview-recording.${extension}`; state.recordingDownloaded = true; link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});

function stopMic() {
  if (state.recognition && state.listening) state.recognition.stop();
  state.listening = false; $("mic-button").classList.remove("recording"); $("mic-button").innerHTML = "<span>◉</span> Start mic";
  $("speech-state").textContent = "Ready"; $("speech-state").classList.remove("active");
}

$("mic-button").addEventListener("click", () => {
  if (state.listening) { stopMic(); return; }
  const SpeechRecognition = speechConstructor();
  if (!SpeechRecognition) { toast("Speech recognition is unavailable here. Type the transcript turn instead."); return; }
  const recognition = new SpeechRecognition();
  recognition.continuous = true; recognition.interimResults = true; recognition.lang = "en-US";
  if ("processLocally" in recognition && !$("online-consent").checked) recognition.processLocally = true;
  else if (!$("online-consent").checked) { toast("This browser may send speech to an online service. Enable the consent checkbox or type the transcript."); return; }
  state.recognition = recognition;
  recognition.onstart = () => {
    state.listening = true; $("mic-button").classList.add("recording");
    $("mic-button").innerHTML = "<span>◉</span> Stop mic"; $("speech-state").textContent = "Listening · review transcript before adding";
    $("speech-state").classList.add("active");
  };
  recognition.onresult = (event) => {
    let finalText = "";
    for (let i = event.resultIndex; i < event.results.length; i += 1) if (event.results[i].isFinal) finalText += event.results[i][0].transcript;
    if (finalText) $("turn-text").value = `${$("turn-text").value}${$("turn-text").value ? " " : ""}${finalText.trim()}`;
  };
  recognition.onerror = (event) => { $("speech-state").textContent = `Mic: ${event.error}`; toast(`Speech recognition: ${event.error}. You can type instead.`); };
  recognition.onend = () => { state.listening = false; $("mic-button").classList.remove("recording"); $("mic-button").innerHTML = "<span>◉</span> Start mic"; };
  try { recognition.start(); } catch (error) { toast(error.message); }
});

async function getReport() {
  const report = await api("report"); state.lastReport = report;
  renderReport(report); $("report-dialog").showModal();
}

function sourceLabel(evidence) {
  if (evidence.type === "code") return `${evidence.repo} · ${evidence.path}:${evidence.start_line}${evidence.end_line !== evidence.start_line ? `–${evidence.end_line}` : ""}`;
  if (evidence.type === "commit") return `${evidence.repo} · commit ${String(evidence.commit || "").slice(0, 10)}`;
  if (evidence.type === "answer") return `Recorded answer · turn ${evidence.turn || ""}`;
  if (evidence.type === "job_description") return "Job description";
  if (evidence.type === "resume") return "Resume";
  if (evidence.type === "build") return `${evidence.repo} · supplied build output`;
  return evidence.type || "Source";
}

function addEvidenceBlock(parent, evidence) {
  const items = Array.isArray(evidence) ? evidence : [];
  const block = document.createElement("div"); block.className = "report-evidence";
  if (!items.length) {
    block.append(textNode("span", "report-source", "No source citation attached"));
  } else {
    for (const item of items) {
      block.append(textNode("span", "report-source", sourceLabel(item)));
      if (item.quote) block.append(textNode("q", "report-quote", item.quote));
    }
  }
  parent.append(block);
}

function renderReport(report) {
  const content = $("report-content"); content.replaceChildren();
  const overview = document.createElement("section"); overview.className = "report-overview";
  const verdict = report.verdict === "Author" ? "Signals align · review evidence" : (report.verdict || "Inconclusive");
  overview.append(textNode("span", `report-verdict ${String(report.verdict || "inconclusive").toLowerCase()}`, verdict));
  overview.append(textNode("p", "report-summary", report.summary || "Review the evidence and interview answers below."));
  overview.append(textNode("p", "report-muted", "Evidence and answer levels are review signals. They do not prove authorship or make a hiring decision."));
  content.append(overview);

  const projects = document.createElement("section"); projects.className = "report-section";
  projects.append(textNode("h3", "", "Project review"));
  if (!report.projects?.length) projects.append(textNode("p", "report-muted", "No project entries were found in the supplied resume."));
  for (const project of report.projects || []) {
    const card = document.createElement("article"); card.className = "report-card";
    const head = document.createElement("div"); head.className = "report-card-head";
    head.append(textNode("h4", "", project.name || "Project"), textNode("span", "report-status", project.verdict || "Inconclusive"));
    card.append(head);
    if (project.repo) card.append(textNode("p", "report-muted", `Repository: ${project.repo}`));
    addEvidenceBlock(card, project.evidence); projects.append(card);
  }
  content.append(projects);

  const signals = document.createElement("section"); signals.className = "report-section";
  signals.append(textNode("h3", "", "Interview signals"));
  const skillGrid = document.createElement("div"); skillGrid.className = "report-signal-grid";
  for (const [name, value] of Object.entries(report.skills || {})) {
    const card = document.createElement("article"); card.className = "report-card";
    card.append(textNode("h4", "", name.replaceAll("_", " ")));
    card.append(textNode("p", "report-level", value.level == null ? "Not assessed" : `Level ${value.level} · provisional`));
    addEvidenceBlock(card, value.evidence); skillGrid.append(card);
  }
  signals.append(skillGrid);
  if (report.job_fit?.length) {
    signals.append(textNode("h4", "report-subhead", "Role requirements"));
    for (const fit of report.job_fit) {
      const card = document.createElement("article"); card.className = "report-card report-fit";
      card.append(textNode("p", "", fit.requirement));
      card.append(textNode("span", "report-level", fit.level == null ? "Not assessed" : `Level ${fit.level} · provisional`));
      addEvidenceBlock(card, fit.evidence); signals.append(card);
    }
  }
  content.append(signals);
  $("report-json").textContent = JSON.stringify(report, null, 2);
}
$("view-report").addEventListener("click", () => getReport().catch((error) => toast(error.message)));
$("close-report").addEventListener("click", () => $("report-dialog").close());
$("export-session").addEventListener("click", async () => {
  try { await getReport(); }
  catch (error) { toast(error.message); }
});
$("download-report").addEventListener("click", () => {
  if (!state.lastReport) return;
  const blob = new Blob([JSON.stringify({ candidate_id: state.candidateId, interview_mode: state.mode, focus: state.focus,
    duration_minutes: state.durationMinutes, private_interviewer_notes: $("private-notes").value, report: state.lastReport,
    transcript: state.transcript, github_repository_context: state.githubFacts }, null, 2)], { type: "application/json" });
  const link = document.createElement("a"); link.href = URL.createObjectURL(blob); link.download = "probe-ai-interview-session.json"; link.click(); URL.revokeObjectURL(link.href);
});

window.addEventListener("beforeunload", () => { if (state.listening) stopMic(); if (state.recorder?.state === "recording") state.recorder.stop(); releaseMedia(); });

if (window.location.protocol !== "file:") {
  api("status", undefined, "GET").then(async (session) => {
    if (!session.active) return;
    renderBrief(session.brief); applySessionInfo(session); startTimer(); state.githubFacts = session.github; renderGitHub(session.github);
    restoreTranscript(session.transcript); state.pending = session.pending;
    updateSuggestion(session.suggestion); setLive(true);
    try { renderNotes(await api("notes")); } catch (error) { toast(error.message); }
    toast("Restored the active local interview session.");
  }).catch(() => toast("Could not check the local interview session. Reload after starting the server."));
}



const guideCopy = {
  setup: ["Prepare the evidence", "Add the role, resume, and local repository. Probe AI reads the checkout as data and keeps the interviewer in control."],
  conversation: ["Follow the conversation", "Review a focused question, record what was actually asked, and capture the candidate’s answer in the transcript."],
  evidence: ["Inspect the evidence", "Check each claim beside its source. Unverified means the available evidence did not establish it; it is not a falsehood verdict."],
  notes: ["Keep useful notes", "Save private observations and follow-up topics for this local session. Notes stay in the running server’s memory."],
  report: ["Review the session", "Bring the conversation, provisional signals, and source citations together for a careful interviewer review."]
};
let guideActive = "setup";
function updateGuidePosition(key, animate = true) {
  const nav = $("agent-nav"), button = nav?.querySelector(`[data-guide="${key}"]`), character = $("guide-character");
  if (!nav || !button || !character) return;
  const top = button.offsetTop + (button.offsetHeight - character.offsetHeight) / 2;
  character.style.setProperty("--guide-y", `${top}px`);
  character.classList.toggle("guide-character-settled", animate);
}
function chooseGuideSection(key) {
  guideActive = key;
  const [title, copy] = guideCopy[key] || guideCopy.setup;
  $("agent-tip").innerHTML = `<strong>${title}</strong><span>${copy}</span>`;
  document.querySelectorAll(".guide-nav-button").forEach((button) => {
    const active = button.dataset.guide === key;
    button.classList.toggle("is-active", active);
    if (active) button.setAttribute("aria-current", "location"); else button.removeAttribute("aria-current");
  });
  updateGuidePosition(key);
}
function setGuideAvailability() {
  document.querySelectorAll(".guide-nav-button").forEach((button) => {
    button.disabled = state.active ? button.dataset.guide === "setup" : button.dataset.guide !== "setup";
  });
  if (state.active && guideActive === "setup") chooseGuideSection("conversation");
  if (!state.active && guideActive !== "setup") chooseGuideSection("setup");
}
function setGuideOpen(open) {
  const panel = $("agent-panel"), toggle = $("agent-toggle");
  panel.classList.toggle("is-open", open);
  panel.setAttribute("aria-hidden", String(!open));
  toggle.setAttribute("aria-expanded", String(open));
  toggle.setAttribute("aria-label", open ? "Close Probe AI guide" : "Open Probe AI guide");
  $("probe-agent").classList.toggle("guide-open", open);
  if (open) requestAnimationFrame(() => updateGuidePosition(guideActive, false));
}
$("agent-toggle").addEventListener("click", () => setGuideOpen(!$("agent-panel").classList.contains("is-open")));
$("agent-close").addEventListener("click", () => { setGuideOpen(false); $("agent-toggle").focus(); });
$("agent-nav").addEventListener("click", (event) => {
  const button = event.target.closest(".guide-nav-button");
  if (!button || button.disabled) return;
  const key = button.dataset.guide;
  chooseGuideSection(key);
  if (key === "report") {
    $("view-report").click();
    if (window.matchMedia("(max-width: 760px)").matches) setGuideOpen(false);
    return;
  }
  document.getElementById(button.dataset.section)?.scrollIntoView({ behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth", block: "start" });
  if (window.matchMedia("(max-width: 760px)").matches) setGuideOpen(false);
});
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && $("agent-panel").classList.contains("is-open")) setGuideOpen(false);
});
window.addEventListener("resize", () => { if ($("agent-panel").classList.contains("is-open")) updateGuidePosition(guideActive, false); });
setGuideAvailability();


let selectedMainSection = "setup";
const mainNavTargets = {
  setup: "setup",
  conversation: "conversation-section",
  evidence: "evidence-section",
  notes: "notes-section",
  report: "report-section"
};
function setMainNavAvailability() {
  document.querySelectorAll("[data-app-nav]").forEach((button) => {
    const key = button.dataset.appNav;
    const enabled = state.active ? key !== "setup" : key === "setup";
    button.disabled = !enabled;
    const active = key === selectedMainSection;
    if (active) button.setAttribute("aria-current", "location"); else button.removeAttribute("aria-current");
  });
}
document.querySelector(".primary-nav")?.addEventListener("click", (event) => {
  const button = event.target.closest("[data-app-nav]");
  if (!button || button.disabled) return;
  const key = button.dataset.appNav;
  selectedMainSection = key;
  setMainNavAvailability();
  if (key === "report") { $("view-report").click(); return; }
  document.getElementById(mainNavTargets[key])?.scrollIntoView({
    behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth",
    block: "start"
  });
});
setMainNavAvailability();


function updateSessionSnapshot() {
  const questions = state.transcript.filter((turn) => turn.speaker === "interviewer").length;
  const answers = state.transcript.filter((turn) => turn.speaker === "candidate").length;
  const claims = (state.brief?.projects || []).reduce((total, project) => total + (project.claims?.length || 0), 0);
  if ($("snapshot-questions")) $("snapshot-questions").textContent = String(questions);
  if ($("snapshot-answers")) $("snapshot-answers").textContent = String(answers);
  if ($("snapshot-claims")) $("snapshot-claims").textContent = String(claims);
}

$("jump-notes").addEventListener("click", () => {
  selectedMainSection = "notes";
  setMainNavAvailability();
  $("private-notes").focus({ preventScroll: true });
  $("notes-section").scrollIntoView({ behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth", block: "center" });
});
