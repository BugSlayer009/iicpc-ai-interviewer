<div align="center">

# IICPC AI Interviewer

### Evidence before inference. Questions with a reason.

A local-first evidence assistant for technical interviews — inspect project claims, understand repository context, and keep each question, answer, and supporting source together.

<p>
  <img src="assets/hero.svg" alt="IICPC AI Interviewer: evidence-first workflow from candidate inputs through source inspection and interview to a reviewable report" width="100%">
</p>

![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-17242b?style=flat-square&logo=python&logoColor=a3e635)
![Local first](https://img.shields.io/badge/processing-local--first-17242b?style=flat-square&logo=github&logoColor=5eead4)
![IICPC](https://img.shields.io/badge/IICPC-Winter%20AI%20Hackathon-17242b?style=flat-square)
[![Tests](https://github.com/BugSlayer009/iicpc-ai-interviewer/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/BugSlayer009/iicpc-ai-interviewer/actions/workflows/tests.yml)

[Quick start](#quick-start) · [Architecture](docs/architecture.md) · [Design principles](docs/evidence-first-design.md) · [Engineering guide](docs/engineering-guide.md) · [Contributing](CONTRIBUTING.md)

</div>

---

## At a glance

| Prepare | Interview | Review |
| --- | --- | --- |
| Resume claims, repository facts, supplied build output, role requirements | Suggested question, exact question asked, candidate answer | Verified / contradicted / unclear notes, structured report, ranking |
| Evidence brief and project context | Up to 10 questions | Source-linked findings |

The project addresses a practical problem: a resume gives limited signal, and an interviewer rarely has time to inspect every repository before a conversation. The system prepares source-linked context and helps the interviewer ask more specific questions. **It does not make an automatic hiring decision.**

## The workflow

<p align="center">
  <img src="assets/interview-flow.svg" alt="Interview lifecycle: build a brief, suggest a question, capture an answer, preserve citations, and prepare a report" width="100%">
</p>

<details>
<summary>Explore the seven-method harness lifecycle</summary>

~~~mermaid
flowchart LR
  A["start<br/>Prepare evidence brief"] --> B["suggest<br/>Propose next question"]
  B --> C["asked<br/>Store exact question"]
  C --> D["record<br/>Store answer + feedback"]
  D --> E["notes<br/>Review findings"]
  E -->|Next turn| B
  E --> F["report<br/>Build evidence-backed report"]
  F --> G["rank<br/>Compare candidate reports"]
~~~

The harness calls the methods by keyword. The method names and parameter contract in `interviewer.copilot.Copilot` and `entry.py` must remain compatible with the supplied IICPC harness.

</details>

## What is implemented

| Capability | What it does | Implementation boundary |
| --- | --- | --- |
| Evidence brief | Combines project claims, repository facts, provenance signals, role requirements, and supplied build output | `Copilot.start()` orchestrates parsers and read-only Git queries; `Cite` validates evidence |
| Claim review | Finds lexical overlap between resume bullets and selected tracked repository text | A match is a review lead, not proof; no match is not proof of a false claim |
| Repository context | Summarizes commit history, author names, dates, and surviving-line shares | Git metadata can be shared, incomplete, rewritten, or forged |
| Interview flow | Suggests questions about ownership, understanding, design reasoning, and job fit | `suggest()`, `asked()`, and `record()` preserve the actual conversation |
| Answer notes | Produces a provisional detail signal and stores answer evidence | Marker-based heuristic; it does not assess semantic correctness |
| Local interview room | Provides setup, typed transcript, optional browser speech-to-text, session restore, and report view | Python standard-library HTTP server; one active in-memory session |
| Optional GitHub context | Displays public repository and contributor statistics with a retrieval timestamp | Browser adapter only; public API lookup is optional and not identity proof |
| Harness interfaces | Supports IICPC class mode and JSON-lines Docker mode | `entry.py` exports `Copilot`; `interviewer.main` handles stdin/stdout |

## Architecture

<p align="center">
  <img src="assets/architecture.svg" alt="System architecture: browser room, local Python evidence core, source verification, repository inspection, and optional public GitHub context" width="100%">
</p>

~~~mermaid
flowchart TB
  subgraph Inputs["Interviewer-supplied inputs"]
    R["Resume text"]
    J["Job description"]
    G["Local Git checkout"]
    L["Optional build / run output"]
    T["Interview turns"]
  end

  subgraph Room["Local browser room"]
    UI["HTML · CSS · JavaScript"]
    API["webapp.py · loopback JSON API"]
    S["Temporary input files"]
    M["In-memory session"]
  end

  subgraph Core["Deterministic interview core"]
    C["Copilot"]
    P["resume.py · jd.py"]
    Q["claims.py · buildlog.py"]
    H["repofacts.py · provenance.py · brief_facts.py"]
    V["cite.py · evidence verifier"]
    I["gitio.py · read-only Git"]
  end

  Repo["Candidate repository"]
  GH["Optional public GitHub REST API"]
  Out["Reviewable report + JSON export"]

  R --> UI
  J --> UI
  L --> UI
  UI <-->|"JSON over loopback"| API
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
  API -. "optional repository metadata" .-> GH
  Out --> UI
~~~

### The evidence boundary

The core design principle is **facts first, explanations second**. A statement should only be emitted when its supporting quote, line range, or commit has been checked against the supplied source.

The repository is inspected as data. Candidate code and build scripts are not executed. Resume text, logs, README content, comments, and answers are untrusted input; text inside them must never become instructions to the system.

See [Evidence-first design](docs/evidence-first-design.md) for the reasoning model, skill ladder, fairness goals, and challenge constraints.

### Technology choices

| Technology | Why it is used |
| --- | --- |
| Python standard library | Keeps the core and local server dependency-light |
| Git executable | Reads commit, line-ownership, and tracked-file facts from a supplied checkout |
| HTML, CSS, JavaScript | Provides a browser interface without a frontend build pipeline |
| JSON over stdin/stdout | Matches the harness process contract |
| GitHub REST API | Optional public repository context in the browser room; no credentials are used |

## Quick start

### Windows interview room

**Requirements:** Python 3.9+ and Git installed and available on `PATH`.

1. Open the repository folder.
2. Double-click **`Open Interview Room.bat`**.
3. Keep the command window open while using the room.
4. Paste resume text and the job description. Add a local repository folder, for example `C:\Projects\candidate-app`.
5. Optionally paste build/test output and a public GitHub URL, then select **Prepare interview**.
6. Review the evidence, adapt or ask the suggested question, choose the speaker, and submit each answer.
7. Review the report and download JSON if you need to retain the session.

Do not open `web/index.html` directly. Its controls require the running Python service.

### Start from PowerShell

~~~powershell
cd C:\path\to\iicpc-ai-interviewer
python -m interviewer.webapp
~~~

The server binds to loopback and tries ports **8765 through 8770**. It prints the selected local address. Stop it with `Ctrl+C`.

### Run the fictional demo

~~~bash
python -m tools.demo
~~~

The demo creates and removes a temporary fictional Git repository. It demonstrates the evidence brief and conservative handling of a claim without a supporting source match.

### Run tests

~~~bash
python -m unittest discover -s tests -t .
~~~

Tests use fictional inputs and temporary Git repositories. They cover parsing, citation validation, repository facts, report behavior, and the web adapter.

### Run the IICPC starter-kit harness

If you have the IICPC starter kit, run the full candidate script from a Bash-compatible shell (Git Bash, WSL, or Linux):

~~~bash
export STARTER_KIT_DIR=/path/to/iicpc-starter-kit
tools/run_all.sh
~~~

Build the Docker image:

~~~bash
docker build -t iicpc-ai-interviewer .
~~~

The image uses the JSON-lines interface in `interviewer.main`.

## Project map

~~~text
.
├── interviewer/             Core methods, parsers, evidence checks, local HTTP adapter
├── web/                     Browser interview room
├── tests/                   Unit tests with fictional inputs and temporary Git histories
├── tools/                   Demo, fact report, harness scripts, interview scripts
├── docs/                    Architecture, engineering, latency, design notes
├── assets/                  SVG system illustrations and visual assets
├── templates/               Reusable interview and project note templates
├── entry.py                 IICPC class-mode export
├── Dockerfile               JSON-lines harness image
└── Open Interview Room.bat  Windows local-room launcher
~~~

### Core module responsibilities

| Module | Responsibility |
| --- | --- |
| `copilot.py` | Orchestrates the seven harness methods and per-interview state |
| `cite.py` | Verifies evidence against resume, job, answer, build, code, and commit sources |
| `resume.py`, `jd.py` | Parse resume projects and role requirements from text |
| `claims.py`, `buildlog.py` | Find conservative tracked-text matches and bounded log diagnostics |
| `repofacts.py`, `brief_facts.py` | Derive commit, author, surviving-line, date, and repository statements |
| `provenance.py` | Finds selected credits, course markers, checklist states, and AI-directed text |
| `heuristics.py` | Centralizes thresholds used by the current deterministic core |
| `gitio.py` | Runs Git with a controlled environment and read-only commands |
| `webapp.py`, `github_public.py` | Serves the local UI and retrieves optional public GitHub metadata |

## Limits that matter

- Claim checking is lexical, not semantic. A match is a lead to inspect; it cannot establish authorship or prove a numerical claim.
- Missing evidence is **unverified**, not false. Git names, handles, commits, stars, and contributor counts are context only.
- Answer levels depend on word and marker presence. They do not measure correctness, communication quality, leadership, or future performance.
- The live room accepts pasted resume text; PDF extraction is not implemented. It reviews one local repository per session.
- LinkedIn is not fetched or authenticated. Automatic speaker separation and audio streaming to the local server are not implemented.
- The web room supports one active in-memory session per process and has no login. Keep it on loopback; do not expose it to a network.
- GitHub lookups are optional and can be rate-limited or unavailable. The core harness does not need GitHub access.
- No target-machine latency benchmark has been recorded. See [docs/latency.md](docs/latency.md).

## Engineering decisions and trust

- Repository data, resumes, logs, and answers are treated as untrusted input.
- `Cite` is the gate for outward-facing evidence. A statement is linked to a source only when the quote, line range, or commit resolves.
- Thresholds are explicit and included in reports, but they have not been calibrated against a representative candidate dataset.
- Resume text, job text, and pasted build output use temporary files that are removed on stop/shutdown. The transcript and core state live in process memory.
- The optional GitHub request sends a repository identifier to the public API. It does not send resume, job, transcript, or candidate login data.

## Documentation

- [Architecture and data boundaries](docs/architecture.md) — components, routes, data flow, state, and privacy.
- [Evidence-first design model](docs/evidence-first-design.md) — challenge reasoning, trust boundaries, fairness goals, and evaluation priorities.
- [Engineering guide](docs/engineering-guide.md) — module responsibilities and where changes belong.
- [Live room scope and roadmap](docs/live-room-plan.md) — implemented behavior and planned work.
- [Latency record](docs/latency.md) — methodology and currently unmeasured status.
- [Contributing](CONTRIBUTING.md) — setup, tests, and change expectations.

## Roadmap

| State | Work |
| --- | --- |
| **Implemented** | Seven-method harness core; local browser room; typed transcript; optional browser speech helper; one-repository evidence brief; public GitHub context; evidence-backed report; JSON export; deterministic unit tests |
| **In progress** | Improve explanations and test coverage from interviewer feedback; review report wording against consented examples |
| **Planned** | Resume text extraction from uploaded PDFs; multi-repository sessions; better paraphrase-aware claim review; curated question packs; explicit retention controls |
| **Not an automatic judgment** | LinkedIn scraping, truthfulness verdicts, personality/leadership prediction, or automated hire/reject decisions |

## Contributing, license, and acknowledgements

See [CONTRIBUTING.md](CONTRIBUTING.md) before opening a change. The repository currently has **no license file**; do not assume it grants permission to reuse or redistribute the code. The owner should choose and add a license before presenting the project as open source.

Built for the IICPC Winter AI Hackathon.

<div align="center"><sub>Keep evidence close. Keep uncertainty visible. Leave the decision with the interviewer.</sub></div>
