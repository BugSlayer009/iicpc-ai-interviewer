# Live room scope and roadmap

## Product intent

Give an interviewer a quiet evidence assistant beside the conversation. Keep the candidate's supplied claims, the question actually asked, the submitted answer, and source references together for review. The interviewer remains responsible for interpretation and hiring decisions.

## Current implementation

The live room is implemented as a local browser UI served by `python -m interviewer.webapp`.

- The workspace uses a compact responsive navigation rail for setup, live conversation, evidence, notes, and the report. The interview screen uses the dark Probe AI design system and keeps the question, transcript, evidence, and notes in distinct work areas.
- The active-session header shows the interviewer-provided candidate label and focus. A session snapshot counts actual interviewer questions, candidate responses, and parsed resume claims; it does not imply a skill score or confidence verdict.
- A setup form accepts pasted resume and role text, one existing local Git repository folder, an optional public GitHub URL/login, and optional pasted build/test output.
- Setup includes an optional candidate label, copilot or deterministic AI-guided mode, interview focus, and a 15/30/45/60-minute browser timer. AI-guided mode asks from the same fixed evidence-aware plan; no language model is used.
- A `Copilot` instance creates the evidence brief and plans up to ten questions. The room displays claim matches, repository facts, selected provenance signals, log diagnostics, question suggestions, and a readable report.
- The interviewer can accept a suggested question or type the exact one used. Speaker selection is explicit. Typed turns always work.
- Optional browser speech recognition adds recognized text to the editable field. It does not stream audio to the Python process. If browser-local recognition is unavailable, the online-service option requires a consent checkbox.
- Optional audio recording and camera preview use browser media APIs. Recording requires an explicit checkbox confirming both participants agreed, is off by default, remains in browser memory, and can be downloaded locally. It is not uploaded or persisted across refresh; device access depends on a secure browser context and browser support.
- Transcript and copilot state are kept in the local server process. A page refresh restores the current session; stopping or closing the server clears it. The report can be downloaded as JSON.
- Private interviewer notes are bounded and kept in the active local server session. They can be included in the JSON export. The client countdown restarts after a page refresh.
- Supplying a public GitHub repository URL causes an optional unauthenticated lookup of public repository and contributor metadata. This is context, not identity proof.

## Not implemented

- Resume PDF upload or extraction, LinkedIn integration/scraping, automatic speaker diarization, server-side recording storage, and provider-backed transcription.
- Multiple repositories in one live-room setup, multiple simultaneous sessions, user accounts, or durable server-side session storage.
- Semantic claim verification, a calibrated answer model, personality or leadership prediction, and automatic hire/reject recommendations.

## Roadmap

1. **Input quality:** add safe resume text extraction and multiple repository inputs while preserving source boundaries and explicit citations.
2. **Question coverage:** create reviewed prompt sets for debugging, trade-offs, team coordination, and hypothetical constraints. Keep questions adaptable and answers human-reviewed.
3. **Evaluation:** build a consented fictional/annotated dataset for false-match, missed-match, and answer-signal review before changing any thresholds.
4. **Session lifecycle:** add clear retention controls and a recoverable session file format before considering multi-user operation.
5. **Deployment hardening:** only if needed, design authentication, request limits, storage, and network protections before exposing the service beyond loopback.

## Evidence rules

- A lexical match is a lead to inspect, not proof that a claim is true or that a candidate authored the code.
- Missing evidence means unverified; it is never automatically a contradiction.
- Git identity, contributor counts, stars, and profile links are context only.
- Behavioral and skill signals stay tied to an answer and question. They are not stable-trait or future-performance predictions.

