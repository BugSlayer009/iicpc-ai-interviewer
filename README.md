<div align="center">

# Probe AI

### An evidence-first workspace for thoughtful technical interviews.

Probe AI is a local-first interview intelligence workspace with a live command center, source-linked project review, a deterministic interview copilot, saved candidate sessions, and evidence-based reports.

<br>

![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-24553a?style=flat-square&logo=python&logoColor=c7e8b3)
![Local first](https://img.shields.io/badge/processing-local--first-24553a?style=flat-square&logo=github&logoColor=76bd8f)
![IICPC](https://img.shields.io/badge/IICPC-Winter%20AI%20Hackathon-24553a?style=flat-square)
[![Tests](https://github.com/BugSlayer009/iicpc-ai-interviewer/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/BugSlayer009/iicpc-ai-interviewer/actions/workflows/tests.yml)

<br>

[Quick start](#quick-start) · [Architecture](docs/architecture.md) · [Deployment](docs/deployment.md) · [Engineering guide](docs/engineering-guide.md) · [Contributing](CONTRIBUTING.md) · [Limitations](#limits-that-matter)

<br>

<img src="assets/interview-room-preview.svg" alt="Illustrative local interview room with fictional Task API data, a transcript, an unverified claim, and a provisional answer signal" width="920">

</div>

---

## The interview problem

An interviewer may have a resume, a repository link, a role description, and a short meeting slot. Checking claims and choosing useful follow-up questions takes time; repository statistics can also look more conclusive than they are.

This project brings those materials beside the conversation. It reads one local Git checkout, extracts resume claims and role requirements from pasted text, checks for source-level matches, suggests a structured question path, records the exact question and answer, and produces a report with citations. The interviewer stays in control of interpretation.

**The design rule:** make the source easy to inspect, and keep “not verified” separate from “false.”

<p align="center"><img src="assets/evidence-pulse.svg" alt="Source checked: evidence travels with each conclusion" width="360"></p>

## What Probe AI includes

| Capability | What it does | How it works |
| --- | --- | --- |
| Evidence brief | Lists project claims, repository facts, provenance signals, and supplied build output | `Copilot.start()` combines small parsers and read-only Git queries; `Cite` validates returned evidence |
| Claim review | Shows when tracked repository text overlaps with a resume bullet | A deterministic lexical scan checks selected tracked text files; a match is a review lead, not proof |
| Repository context | Summarizes commit history, author names, dates, and surviving-line shares | Local Git commands inspect the supplied checkout; provenance checks report selected markers with citations |
| Candidate research | Searches saved records by text, role and record state; opens a source-derived relationship map, project claims, transcript terms and review report | The candidate workspace operates on persisted interview snapshots; repeated terms show frequency, not proficiency |
| Interview flow | Suggests up to 10 questions about ownership, understanding, design reasoning, and job fit | `suggest()` proposes, `asked()` stores the question actually used, and `record()` stores an answer |
| Answer notes | Gives a provisional detail signal and keeps the submitted answer citation | A transparent marker-based rubric in `heuristics.py`; it does not assess meaning or truth |
| Command center and local interview room | Adds a dark intelligence workspace, state-driven network, procedural 3D penguin, candidate label, human-led or deterministic AI-guided flow, focus, timer, typed/speech transcript, notes, and report | The Python server serves the UI on loopback. Active session state stays in memory; saved completed sessions and reports are stored in a local SQLite database. The network reflects real available data and active session state |
| Optional GitHub context | Displays public repository stats and contributor statistics with a retrieval timestamp | The web adapter queries GitHub's public REST API when a public repository URL is supplied; no GitHub token is used |
| Harness and JSONL entry points | Supports IICPC class mode and a line-oriented Docker interface | `entry.py` exposes `Copilot`; `interviewer.main` reads one JSON request per stdin line |

<details>
<summary>View the interview session flow</summary>

```mermaid
flowchart LR
  A[Prepare local inputs] --> B[Build source-linked brief]
  B --> C[Review suggested question]
  C --> D[Store exact question]
  D --> E[Record candidate answer]
  E --> F[Show provisional signal and citation]
  F -->|Next turn| C
  F --> G[Review report]
  G --> H[Download JSON]
```

</details>

<p align="center"><img src="assets/interview-flow.svg" alt="Interview lifecycle from evidence brief through question, answer and report" width="920"></p>

## Architecture

The system has a local browser adapter and a deterministic core. The optional GitHub lookup is isolated to the web adapter; the core harness does not make network calls.

```mermaid
flowchart TB
  subgraph Inputs[Interviewer supplied]
    R[Resume text]
    J[Role description]
    G[Local Git checkout]
    L[Optional build or test output]
    T[Interview turns]
  end
  subgraph Room[Local browser room]
    UI[HTML · CSS · JavaScript]
    API[webapp.py · loopback JSON API]
    S[Temporary text files]
    M[In-memory session and transcript]
  end
  subgraph Core[Deterministic interview core]
    C[Copilot]
    P[resume.py · jd.py]
    Q[claims.py · buildlog.py]
    H[repofacts.py · provenance.py · brief_facts.py]
    V[cite.py · evidence verifier]
    I[gitio.py · read-only Git]
  end
  Repo[Candidate repository files and history]
  GH[GitHub public REST API]
  Out[Human-readable report and downloadable JSON]

  R --> UI
  J --> UI
  L --> UI
  UI <-->|JSON over 127.0.0.1| API
  API --> S
  API --> M
  API --> C
  C --> P
  C --> Q
  C --> H
  P --> V
  Q --> V
  H --> V
  Q --> I
  H --> I
  I --> Repo
  G --> Repo
  T --> API
  C --> Out
  API -. optional repo metadata lookup .-> GH
  Out --> UI
```

### One brief, then one turn at a time

```mermaid
sequenceDiagram
  actor Interviewer
  participant Browser
  participant Local as Python web adapter
  participant Copilot
  participant Sources as Parsers, Git and Cite
  Interviewer->>Browser: Paste resume, role, repo path and optional log
  Browser->>Local: POST /api/start
  Local->>Copilot: start(...)
  Copilot->>Sources: Parse and inspect supplied sources
  Sources-->>Copilot: Facts with validated citations
  Copilot-->>Browser: Brief and first suggestion
  loop Interview turns
    Interviewer->>Browser: Accept or type exact question
    Browser->>Local: POST /api/asked
    Local->>Copilot: asked(question)
    Interviewer->>Browser: Review and submit the answer
    Browser->>Local: POST /api/record
    Local->>Copilot: record(answer)
    Copilot-->>Browser: Provisional answer signal
  end
  Interviewer->>Browser: Review report / download JSON
  Browser->>Local: POST /api/report
  Local-->>Browser: Structured evidence and interview report
```

The browser speech feature is an optional input helper. It places recognized text in the editable transcript field; the interviewer reviews and submits that text. If the browser cannot use its local recognition path, the UI requires an explicit opt-in before the browser may use an online speech service. Audio is not sent to the Python API. The room also supports explicit-consent, browser-local audio or optional camera recording with a downloadable WebM/MP4 file; recordings are never uploaded and are lost on refresh unless downloaded. Candidate label, mode, focus and duration are set at interview creation. In AI-guided mode, the deterministic question plan is presented to the candidate and their typed or dictated answer advances the plan; this is not an LLM interviewer. Private interviewer notes stay in server memory and can be included in the downloaded JSON.

<p align="center"><img src="assets/architecture.svg" alt="Architecture from interviewer inputs through the local room and deterministic evidence core to a reviewable report" width="920"></p>

### Technology choices

| Technology | Why it is here | Where it is used |
| --- | --- | --- |
| Python standard library | Keeps the harness and local server dependency-light and inspectable | Core analysis, HTTP adapter, JSON, temp files, and public API requests |
| Git executable | Reads commit, line ownership, and tracked-file facts from an existing checkout | `gitio.py`, `repofacts.py`, `provenance.py`, and claim scan |
| HTML, CSS, JavaScript | Ships a small browser interface without a frontend build pipeline | `web/` |
| JSON over stdin/stdout | Matches the harness's process contract and keeps output machine-readable | Docker and class-mode runner |
| GitHub REST API | Adds public repository context in the optional local-room flow | `github_public.py`; no credentials or resume data are sent |

## Quick start with Probe AI

### Windows interview room

**Requirements:** Python 3.9 or newer and Git installed and available on `PATH`.

1. Open this repository folder.
2. Double-click **`Open Interview Room.bat`**.
3. Leave the command window open. It starts the local service and opens the room in your browser.
4. Paste resume text and the job description. Add a local repository folder, for example `C:\Projects\candidate-app`.
5. Optionally paste build/test output and a public GitHub URL, then select **Prepare interview**.
6. Review the evidence, ask or adapt the suggested question, choose the speaker, and submit each transcript turn.
7. Review the report and download JSON if you need to keep the session.

Do not open `web/index.html` directly. The page explains the file-view issue, but its controls need the running Python service.

### Local container

See [Local container deployment](docs/deployment.md) for a loopback-only Docker Compose setup. It mounts repositories read-only and is intended for one trusted local interviewer; it does not provide authentication or durable interview storage.

### Start from PowerShell

```powershell
cd C:\path\to\iicpc-ai-interviewer
python -m interviewer.webapp
```

The server binds to loopback and tries ports **8765 through 8770**. It prints the selected local address. Stop it by closing the terminal or pressing `Ctrl+C`.

### Run the fictional demo

```bash
python -m tools.demo
```

The demo creates and removes a temporary, fictional Git repository. Its actual output begins with an evidence brief and marks a claim `unverifiable` when the sample code does not support it:

```text
1. START — evidence brief
Evidence brief. 1 project(s) found and 1 requirement(s) read from the job description.
Claims are checked conservatively against tracked text; a missing match is unclear, never proof of a false claim.
```

### Run tests and the IICPC harness

```bash
python -m unittest discover -s tests -t .
```

The tests build fictional temporary Git repositories and cover parsing, citation validation, repository facts, report behavior, and the web adapter. If you have the IICPC starter kit, run the full candidate script from a Bash-compatible shell (Git Bash, WSL, or Linux):

```bash
export STARTER_KIT_DIR=/path/to/iicpc-starter-kit
tools/run_all.sh
```

The Docker image pins Python 3.11 and installs Git. Build it with `docker build -t iicpc-ai-interviewer .`; the harness uses the JSON-lines interface in `interviewer.main`.

## Project map

```text
.
├── interviewer/          Core methods, parsers, evidence checks, and local HTTP adapter
├── web/                  Browser interview room (HTML, CSS, JavaScript)
├── tests/                Unit tests with fictional inputs and temporary Git histories
├── tools/                Demo, fact report, harness scripts, and interview scripts
├── docs/                 Architecture, live-room scope, latency, and project notes
├── assets/               Hand-authored SVG system and interview-flow illustrations
├── templates/             Reusable interview and project note templates
├── entry.py               IICPC class-mode export
├── Dockerfile             JSON-lines harness image
└── Open Interview Room.bat  Windows local-room launcher
```

### Core module responsibilities

| Module | Responsibility |
| --- | --- |
| `copilot.py` | Orchestrates the seven harness methods, stores per-interview state, and caps a question plan at 10 |
| `cite.py` | Verifies evidence against resume, job, answer, build, code, and commit sources |
| `resume.py`, `jd.py` | Parses resume projects and role requirements from text |
| `claims.py`, `buildlog.py` | Finds conservative tracked-text matches and bounded log diagnostics |
| `repofacts.py`, `brief_facts.py` | Derives commit, author, surviving-line, date, and repository statements |
| `provenance.py` | Finds selected credits, course markers, checklist states, and AI-directed text |
| `heuristics.py` | Centralizes the answer, claim, bulk-history, and timing thresholds used by the core |
| `gitio.py` | Runs Git with a controlled environment; candidate code is never executed |
| `webapp.py`, `github_public.py` | Serves the local UI and performs optional public repository lookups |

## Limits that matter

- A line-level text match is lexical, not semantic. It supports a closer look; it cannot establish that the candidate wrote the code or that a numerical claim is true.
- Missing evidence is reported as **unverified**, not false. Git names, handles, commits, stars, and contributor counts are context only.
- Answer levels depend on word and marker presence. They do not measure correctness, communication quality, leadership, or future performance.
- The live room accepts pasted resume text; PDF extraction is not implemented. It reviews one local repository per session.
- LinkedIn is not fetched or authenticated. Automatic speaker separation, server-side recording storage, and provider-backed transcription are not implemented. Browser speech recognition availability and processing location depend on the browser.
- The web room supports one active session per process and has no login. Active session state and private notes are in memory; completed sessions and reports can be saved to the local SQLite workspace database. The browser timer restarts from its configured duration after a page refresh. Keep the server on its loopback address; do not expose it to a network.
- GitHub lookups are optional and can be rate-limited or temporarily unavailable. The core harness does not need GitHub access.
- No target-machine latency benchmark has been recorded. See [`docs/latency.md`](docs/latency.md); no performance numbers are claimed here.

## Engineering decisions and trust

- Repository data, resumes, logs, and answers are treated as untrusted input. Repository files are inspected as data; builds and scripts are not executed.
- `Cite` is the gate for outward-facing evidence. A statement is only linked to a source when the quote, line range, or commit resolves.
- Thresholds are explicit and included in reports, but they have not been calibrated against a representative candidate dataset. “Deterministic” means repeatable rules, not accurate judgment.
- Resume and job text plus pasted build output use temporary files that are removed on stop/shutdown. The transcript and core state live in process memory; download the report to retain a copy.
- The local room's optional GitHub request sends a repository identifier to the public API. It does not send resume, job, transcript, or candidate login data.

## Documentation and project status

- [Architecture and data boundaries](docs/architecture.md) — components, routes, data flow, state, and privacy.
- [Functionality inventory](docs/functionality-inventory.md) — implemented controls, runtime boundaries, and remaining milestones.
- [Local container deployment](docs/deployment.md) — loopback-only Docker Compose setup and its current limits.
- [Live room scope and roadmap](docs/live-room-plan.md) — implemented behavior and planned work.
- [Latency record](docs/latency.md) — methodology and currently unmeasured status.
- [Decision log template](docs/decision-log.md) and [research log template](docs/research-log.md) — project notes to complete with actual decisions and sources.
- [Contributing](CONTRIBUTING.md) — setup, tests, and change expectations.

### Roadmap

| State | Work |
| --- | --- |
| **Implemented** | Seven-method harness core; navy command center with interactive state-linked network and procedural 3D penguin; local browser room; human-led and deterministic AI-guided question flow; candidate labels, focus and timer; typed transcript; private session notes; opt-in browser speech helper; consent-gated local audio/video capture and download; one-repository evidence brief; public GitHub context; SQLite storage for saved sessions and reports; same-role candidate comparison; evidence-backed report; JSON export; deterministic unit tests |
| **In progress** | Resume file extraction, multi-repository inputs, provider-backed transcription or semantic assessment, and authenticated multi-user operation |
| **Planned** | Text extraction for uploaded resumes; better paraphrase-aware claim review; curated question packs for debugging and situational prompts; consent and retention controls for broader deployment |
| **Not planned as an automatic judgment** | LinkedIn scraping, a truthfulness verdict, personality/leadership prediction, or automated hire/reject decision |

## Contributing, license, and acknowledgements

See [CONTRIBUTING.md](CONTRIBUTING.md) before opening a change. The repository currently has **no license file**; do not assume it grants permission to reuse or redistribute the code. The owner should choose and add a license before presenting the project as open source.

The project is built for the IICPC Winter AI Hackathon. It uses the Python standard library, local Git, and—only for optional public repository context—the GitHub REST API.

<div align="center"><sub>Keep evidence close. Keep uncertainty visible. Leave the decision with the interviewer.</sub></div>


## Engineering audit

- [Function inventory](docs/function-inventory.md)
- [Requirements traceability](docs/requirements-traceability.md)
- [Test results and known limits](docs/test-results.md)
- [Product functionality inventory](docs/functionality-inventory.md)
