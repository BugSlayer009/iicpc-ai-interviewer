# Engineering guide

This guide explains how the implementation fits together and where changes belong. The module map and API reference are in [architecture.md](architecture.md); the current user-facing scope is in [live-room-plan.md](live-room-plan.md).

## Two entry points, one core

### IICPC harness

`entry.py` exports `Copilot` for class mode. `interviewer.main` implements the Docker JSON-lines process: each stdin line names one of `start`, `suggest`, `asked`, `record`, `notes`, `report`, or `rank`, and one JSON reply is written to stdout. Diagnostics go to stderr.

The harness supplies file paths and repository directories. `Copilot.start()` builds a `Cite` instance, parses the resume and job description, matches projects to repositories, collects facts, and prepares a bounded question list. Calls to `asked()` and `record()` advance per-instance interview state. `rank()` compares report objects and does not read repositories.

### Local browser room

`Open Interview Room.bat` changes to the repository folder and runs `python -m interviewer.webapp`. The server serves `web/index.html`, `web/styles.css`, and `web/app.js`, and accepts JSON routes listed in [architecture.md](architecture.md#http-api).

At session start, pasted resume/job text and optional log text are copied into a temporary directory so the existing core can consume its path-based interface. A single local checkout is passed as the repository input. Session and transcript state remain in process memory. `GET /api/status` restores the current brief and transcript after a page refresh. `POST /api/stop` and process shutdown remove the temporary files and clear in-memory data.

## Evidence pipeline

1. `resume.py` extracts project names, bullets, date spans, links, and identity strings from plain text. `jd.py` parses role requirements.
2. `claims.py` reads selected tracked text on the repository's `main` branch and checks distinct term overlap. The threshold lives in `heuristics.py`; lack of overlap is not evidence against a claim.
3. `repofacts.py` and `brief_facts.py` summarize commit history, author metadata, line attribution, and date context. `provenance.py` checks selected credits, markers, and repository text signals.
4. `buildlog.py` reads bounded supplied log output and selects a few error-like lines. The product never runs candidate code or build commands.
5. `cite.py` verifies quotes against resume, job, answer, or build text, and verifies repository line/commit references before evidence is returned.
6. `Copilot.report()` packages project checks and provisional interview signals. The UI renders the report and offers a JSON download.

## Decisions that shape the code

- **Standard library over framework dependencies:** the core, JSON-lines entry point, and local web adapter stay runnable with Python and Git alone. The browser uses plain HTML/CSS/JavaScript.
- **Source validation as a boundary:** analysis code asks `Cite` for evidence rather than constructing citation objects itself. This prevents invented line/commit references.
- **Read-only repository inspection:** the Git wrapper strips inherited `GIT_*` configuration and uses bounded read commands. Repository scripts are not executed.
- **One active local session:** keeping state in memory and temporary files keeps this prototype simple. It is not safe to expose as a multi-user service.
- **Visible, deterministic heuristics:** answer levels and repository signals are inspectable and repeatable, but not calibrated. Changes need tests and clear report explanations.
- **Optional external metadata:** only the web room calls GitHub, and only for public repository facts. The harness core stays offline-capable.

## Tests and demo

Run:

```bash
python -m unittest discover -s tests -t .
python -m tools.demo
```

The tests use fictional data and create temporary repositories. They cover evidence references, resume/job parsing, repository facts, heuristic reports, build-log intake, and question/answer state. The demo writes a fictional repository in a temporary directory under the project root and removes it on exit.

No benchmark data is published. The evaluation machine and IICPC starter kit are required to make meaningful latency claims; see [latency.md](latency.md).

## Security and privacy review points

- Treat all text and repository contents as untrusted. Continue to use `textContent` or DOM nodes for user-provided content; do not interpolate it into executable HTML.
- Keep the server bound to loopback. A public bind would require authentication and a security review.
- Do not send resume text, answers, or job descriptions to the optional GitHub request.
- Keep browser speech behavior explicit. If processing location changes, update the UI disclosure and docs before shipping.
- Preserve temporary-file cleanup on every session-start failure and stop path.
- Do not turn a heuristic result or missing source into a claim about truth, authorship, personality, or candidate suitability.

