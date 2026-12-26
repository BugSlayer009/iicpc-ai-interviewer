# Probe AI functionality inventory

This inventory records behavior found in the current repository. It separates working local behavior from planned or externally dependent features.

## Runtime map

- **Frontend:** vanilla HTML, CSS and JavaScript in `web/`, served by the Python adapter. The app is a single-page workspace, not a set of separately hosted route pages.
- **Backend:** Python standard-library HTTP server bound to loopback, with JSON endpoints for interview setup, turns, notes, reports, history, deletion and comparison.
- **Persistence:** SQLite stores explicitly saved interview snapshots, including candidate label, focus, role description, evidence brief, transcript, report and notes. An active interview is held in the server process until saved; one active interview is supported per process.
- **Analysis:** `interviewer.Copilot` uses deterministic parsing, Git inspection and disclosed heuristics. The repository does not configure a runtime LLM provider. DeepSeek used to write code would not provide runtime AI to this app.
- **External data:** public GitHub repository metadata can be queried when a public repository URL is supplied. Resume, role text and transcript are not sent to GitHub. LinkedIn is not fetched.
- **Identity and access:** no login or authentication is implemented. The server listens on loopback and is intended for one trusted local interviewer.

## Functionality checklist

| Area | Current behavior | State |
| --- | --- | --- |
| Dashboard | Opens on the dark workspace. Saved-record counts, seven-day saved-session activity and node states are derived from local history and current session state. Clickable nodes navigate to actual workspace views. | Implemented |
| Candidate research | Search, role and status filters inspect saved session data. Selecting a record shows its actual projects, claims, interview record, notes, report, a relationship map derived from that record, and a term cloud derived from stored project text and transcript. Term frequency is not a proficiency score. | Implemented |
| Interview preparation | Accepts candidate label, interview mode, focus, duration, pasted resume text, job text, repository folder/name, build output and optional public GitHub URL. Resume files are plain text or Markdown. | Implemented |
| Resume extraction | Parses project names and bullets from supplied text. PDF extraction and structured education/experience extraction are not implemented. | Partial |
| Repository investigation | Reads one supplied local Git checkout and selected tracked text/history. Candidate code is not executed. Source references are produced by the deterministic evidence core. | Implemented |
| Live questions | Uses a deterministic question plan from parsed projects and role requirements. Interviewer can mark a suggestion asked and submit a typed or reviewed dictated answer. | Implemented |
| Speech input | Uses browser speech recognition when available. The transcript remains editable before submission. Permission and recognition failures show feedback; manual entry is available. Browser speech processing can depend on browser services. | Browser-dependent |
| Camera and recording | A user-activated camera/microphone preview and consent checkbox gate local browser recording. The browser creates a downloadable WebM; it is not uploaded or saved in SQLite. | Implemented locally |
| Remote video call | No remote participant connection, signaling service, call-room backend, screen share, or genuine remote video conference is implemented. | Not implemented |
| Penguin assistant | Procedural Three.js penguin with local motion states. During a live session the side panel opens and reflects the planned question and interview state. Suggestions come from deterministic local rules. | Implemented without LLM |
| Notes | Interviewer notes can be explicitly saved with a session and included in a saved record. Active session notes are in server memory until saved. | Implemented |
| History and reports | Saved sessions are persistent. A structured deterministic report can be viewed and exported as JSON. | Implemented |
| Candidate records | Candidate profiles are represented by saved interview records and repeated candidate labels. A separate normalized candidate entity and resume document store are not implemented. | Partial |
| Comparison | Compares selected saved reports only when they have distinct candidate labels and the same non-empty saved job description. The result is an evidence-based comparison aid. Adjustable criteria weights are not exposed. | Partial |
| Hiring workflow | No HR email integration, final approval workflow, candidate archive state, or automated hire/reject decision is implemented. | Not implemented |
| Analytics | Current activity and record counts use saved local sessions. There is no calibrated predictive model, external benchmark, or performance forecast. | Partial |
| Security | Repository code is treated as data and never run. The loopback server has no login, user isolation, or at-rest encryption. | Local single-user only |

## Visible controls and outcomes

- **Sidebar buttons:** switch to overview, candidates, evidence, setup, live workspace, history, report, comparison, or disclosed heuristics.
- **Candidate filters:** search the saved record text, filter by saved role and record state, and sort results. Candidate rows open a profile derived from the selected record.
- **Research graph:** nodes are created only for the selected saved candidate's project, repository, transcript, evidence and report entities. Node selection opens the matching project detail or corresponding evidence/report view.
- **Topic chips:** display counted words from saved project text and transcript. Clicking a term applies it to record search.
- **Interview controls:** start, suggest, mark a question asked, submit an answer, edit notes, save a session, generate/view report and end the active session.
- **Mic button:** starts or stops browser speech recognition. The text is inserted into the editable transcript field. Failure feedback explains permissions or offers manual typing.
- **Camera controls:** preview requires a user click and browser permission. Recording requires a separate explicit agreement checkbox and start click. Stop creates a local downloadable file.
- **Report and history actions:** open saved reports, export JSON and delete a selected saved session. Deletion is local database deletion and cannot be undone in the UI.

## Next engineering milestones

1. **Provider-backed AI:** define and configure a runtime provider through environment-based credentials, structured-output validation, timeout and failure behavior. No API key is committed or assumed. Until configured, the deterministic core remains the active engine.
2. **Normalized candidate records:** add migrations and foreign-key relationships for candidate, job, resume, project, interview and evaluation entities while retaining existing interview snapshots.
3. **Resume documents:** add safe PDF text extraction and validation, then persist extracted text and source metadata.
4. **Live session persistence:** store transcript turns and question status incrementally so a process restart does not lose an unsaved active session.
5. **Review package:** add source-linked criterion summaries, historical event timeline and editable persisted review notes. Keep final hiring decisions with the interviewer.
6. **Remote calls:** add a separately designed and secured signaling/transport service before presenting remote video as supported.
7. **Quality:** add browser-level tests for navigation, filtering, microphone failure, camera consent and local downloads; add database migration and restart tests.

## Dependencies and limits

- Runtime LLM analysis requires an explicitly selected provider and a user-supplied API key stored outside the repository. No provider key is present in the code or this change.
- Microphone, camera and browser speech behavior depend on browser support and permission. The page must be opened through the local launcher at `127.0.0.1`.
- Recording data exists only in browser memory until the interviewer downloads it. Closing or refreshing the page can discard an un-downloaded recording.
- The app is a local single-user tool. It is not ready to expose to a network or use as a multi-tenant HR system.


## Core evaluator audit

The current evaluator now emits source-cited questions based on verified resume/code claims or real commits, keeps job-fit prompts tied to the supplied role, caps answer input, and requires a tracked code-line match before it assigns a non-null skill level. Small spelling differences are tolerated through character 3-gram matching. Explicit unchecked TODO items can contradict a matching resume claim only when no implementation source matches.

See the [function inventory](function-inventory.md), [requirements traceability](requirements-traceability.md), and [test results](test-results.md). The traceability record lists the remaining partial and missing requirements; this repository is not yet a complete submission against the build guide.