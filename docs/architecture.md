# Architecture and data boundaries

The application combines a browser command center, local Python web adapter, saved-session store, and deterministic interview core:

1. `interviewer.Copilot` implements the seven-method IICPC harness contract.
2. `interviewer.webapp` serves the browser command center and interview room through a small JSON HTTP API.
3. `interviewer.storage` stores explicitly saved completed sessions and reports in a local SQLite database. The currently active session remains in process memory.

The local room adds a procedural 3D penguin assistant, an SVG intelligence network whose node status follows actual workspace state, optional public GitHub metadata, and user-selected comparison of saved interviews with the same role description. That network lookup belongs to the web adapter; the core harness and its Git analysis do not make network requests.

## System map

```mermaid
flowchart LR
  subgraph Browser[Browser on the same computer]
    UI[HTML, CSS, JavaScript]
    Speech[Optional browser speech recognition]
  end
  subgraph Local[Python process · 127.0.0.1]
    HTTP[webapp.py · static files and JSON routes]
    Core[Copilot · interview state and report]
    Parsers[resume.py · jd.py]
    Claims[claims.py · tracked text overlap]
    Repo[repofacts.py · provenance.py]
    Build[buildlog.py]
    Cite[cite.py · source validation]
    Git[gitio.py · read-only Git subprocesses]
    Temp[Temporary session files]
    Memory[Active session and transcript in memory]
    DB[SQLite saved sessions and reports]
  end
  GitHub[Optional public GitHub REST API]
  RepoFolder[Interviewer-supplied local Git checkout]

  UI <-->|JSON over loopback| HTTP
  Speech -->|user-reviewed text| UI
  HTTP --> Core
  HTTP --> Temp
  HTTP --> Memory
  HTTP --> DB
  Core --> Parsers
  Core --> Claims
  Core --> Repo
  Core --> Build
  Core --> Cite
  Claims --> Cite
  Repo --> Cite
  Build --> Cite
  Repo --> Git
  Claims --> Git
  Git --> RepoFolder
  HTTP -. optional repository URL only .-> GitHub
```

## Preparation lifecycle

```mermaid
sequenceDiagram
  actor I as Interviewer
  participant UI as Browser UI
  participant HTTP as Local HTTP adapter
  participant C as Copilot
  participant F as Parsers / repository readers
  participant V as Cite verifier
  participant GH as Public GitHub API
  I->>UI: Paste resume, role, local repo path, optional logs
  UI->>HTTP: POST /api/start
  HTTP->>HTTP: Write resume, role, log to temporary session directory
  HTTP->>C: start(resume, repos, job, build_results, mode)
  C->>F: Parse claims, requirements, history, provenance and logs
  F->>V: Request source-backed evidence
  V-->>C: Return only citations that resolve to supplied sources
  opt Public GitHub URL was supplied
    HTTP->>GH: Request public repository and contributor metadata
    GH-->>HTTP: Public repository statistics
  end
  C-->>HTTP: Evidence brief and first question
  HTTP-->>UI: Brief, suggestion, and GitHub context
  UI-->>I: Show source-linked review workspace
```

The GitHub call happens after the core brief is built. It has a five-second timeout per request and can make multiple requests for contributor statistics. A failure becomes an explicit unavailable state; it does not block the local evidence model by design, though the current start request waits for the lookup to finish.

## Interview turn lifecycle

```mermaid
sequenceDiagram
  actor I as Interviewer
  participant UI as Browser UI
  participant HTTP as Local HTTP adapter
  participant C as Copilot
  I->>UI: Accept a suggested question or type one
  UI->>HTTP: POST /api/asked {question}
  HTTP->>C: asked(exact question)
  HTTP->>HTTP: Append question and local time to in-memory transcript
  I->>UI: Type or review speech-to-text candidate answer
  UI->>HTTP: POST /api/record {answer}
  HTTP->>C: record(answer)
  C->>C: Store answer citation and apply marker-based rubric
  C-->>UI: Provisional feedback
  UI->>HTTP: GET /api/status after a page reload
  HTTP-->>UI: Brief, next suggestion, transcript and pending-question state
  I->>UI: Review or export report
  UI->>HTTP: POST /api/report
  HTTP-->>UI: Structured report with source citations
```

The browser speech API only fills the transcript text field. The interviewer must review and submit the text; the Python server does not receive audio. Browser behavior varies. Where local recognition is unavailable, the UI requires an explicit opt-in before using the browser's online speech service.

## Components

| Component | Responsibility | Important limits |
| --- | --- | --- |
| `Copilot` | Implements `start`, `suggest`, `asked`, `record`, `notes`, `report`, and `rank` | At most 10 planned questions and 12 answer notes; deterministic heuristics, not an LLM or hiring decision-maker |
| `resume.py`, `jd.py` | Extract project bullets/links and job requirements from text | Text input only; no PDF parser or profile scraper |
| `claims.py` | Search up to 300 selected tracked text files for at least three distinct meaningful claim terms on one line | Lexical match only; a match is a lead for review, absence is not contradiction |
| `repofacts.py`, `brief_facts.py` | Summarize reachable commit history, author names, dates, and surviving-line shares | Git metadata can be wrong, shared, rewritten, or incomplete |
| `provenance.py` | Surface credits, selected training markers, checklist items, and AI-directed text | A signal is context, not proof of misconduct |
| `buildlog.py` | Read bounded log excerpts and select error-like lines | Does not run a build or reproduce a failure |
| `cite.py` | Verify quote membership and code/commit references before returning a citation | A valid citation proves source presence, not the truth of a broader claim |
| `gitio.py` | Run Git with a controlled environment and read-only commands | Does not run scripts from the candidate repository |
| `webapp.py` | Serve static assets, validate JSON requests, manage the active local session, save and retrieve interview records, compare same-role records, and retrieve optional GitHub metadata | One active session per server process; not designed as a hosted multi-user service |
| `storage.py` | Create and migrate the local SQLite workspace database for saved interviews and reports | Local filesystem data; no authentication or encryption layer |
| `web/` | Browser setup, conversation, source panels, and report export | Transcript restoration lasts only while the Python process remains running |

## HTTP API

The server binds to `127.0.0.1`, trying ports 8765–8770 (six ports starting at 8765). JSON request bodies are limited to 1,000,000 bytes.

| Method and route | Purpose |
| --- | --- |
| `GET /api/status` | Return whether a session is active and restore its brief, suggestion, transcript, metadata, private notes, and pending-answer state |
| `POST /api/start` | Start a session from candidate label, mode, focus, duration, pasted text, and a local repository directory |
| `POST /api/suggest` | Return the next planned question |
| `POST /api/asked` | Store the exact interviewer question; a candidate answer is then expected |
| `POST /api/record` | Store a candidate answer and return a provisional signal |
| `POST /api/notes` | Return answer-backed notes |
| `POST /api/session-note` | Save bounded private interviewer notes in the active server session |
| `POST /api/report` | Return the structured final report |
| `POST /api/stop` | Clear in-memory state and remove temporary session files |

## Candidate research and review views

The candidate research view filters persisted interview snapshots by candidate text, saved job description, record state, and sort order. Its relationship map is built from the selected snapshot's project, repository, transcript, evidence, and report fields. Topic counts come from saved project text and transcript passages; they are frequency indicators and never scores. The review view displays the selected stored report and exports its JSON.

## Storage, privacy, and network boundaries

- Resume text, job text, and pasted build output are written under a Python temporary directory for the active session. `stop` and server shutdown clean it up.
- Copilot state and the active transcript are held in process memory. Refreshing the page restores them from `/api/status`; stopping the server loses the active session. Explicitly saved completed sessions and reports are written to `.probe_ai/workspace.db` and remain available after restart. The downloaded JSON report is also available as a portable copy.
- Candidate label, mode, focus, duration, and private notes are held in that same process memory. The countdown runs in the browser and restarts at the configured duration after a refresh; it is a session aid, not an authoritative wall-clock record.
- AI-guided mode automatically asks from the same deterministic planned question list and accepts typed or reviewed browser-speech answers. The procedural penguin animates locally and changes state with interface activity. Neither feature uses a language model; the question plan is not adaptive semantic assessment.
- Audio/video recordings remain in browser memory and can be downloaded by the user. They are not uploaded, persisted, or accessible after refresh unless downloaded.
- Candidate repository contents stay in the supplied local checkout. The app reads Git metadata and selected tracked text; it never clones a repo or executes candidate code.
- The optional GitHub API receives the public repository URL as a repository lookup. It does not receive the resume, job description, transcript, or supplied candidate login. No GitHub credentials are used.
- Speech-to-text runs in the browser. Online speech processing is possible only when the interviewer enables the disclosed consent checkbox after local recognition is unavailable.
- The service has no login or authentication because it binds only to loopback. Do not expose it through a reverse proxy or bind it to a public interface without designing authentication and request protections first.

## Determinism and testability

The core uses the Python standard library plus the local `git` executable. Claim scanning, report ordering, and tie-breaking are explicitly sorted. Public GitHub metadata is the only network lookup in the web room and is timestamped separately from the core evidence. No latency benchmark has been recorded for the target evaluation machine; see [`latency.md`](latency.md).

The overview's candidate/session counts, activity chart, health indicators, network status, and recent records are derived from the saved workspace and active interview state. No demo candidate data or fabricated performance score is inserted. Candidate comparison only accepts saved sessions with the same non-empty role description and labels its output as a comparison aid.

Run the local tests with `python -m unittest discover -s tests -t .`. They create fictional temporary repositories and check evidence validation, parsing, history facts, question/answer flow, saved role persistence, rejection of cross-role comparisons, and the web adapter's build-log and transcript handling.

