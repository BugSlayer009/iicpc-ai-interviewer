<div align="center">

# IICPC AI Interviewer

### A live interviewer copilot that keeps the conversation beside its evidence.

The project is growing from an IICPC harness into a local interview room. Its first live-room slice prepares an evidence brief from pasted resume and job text plus a local Git checkout, then keeps interviewer questions, candidate answers, and citations in one workspace.

![Python 3.11](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![Local analysis](https://img.shields.io/badge/analysis-local-168B72)
![IICPC](https://img.shields.io/badge/IICPC-Winter%20AI%20Hackathon-7357C8)

</div>

---

## Why this project

A technical interview often starts with a resume bullet and a GitHub link. That leaves the interviewer with several hard questions: **does the repository support the claim, what did the candidate personally build, why were important decisions made, and how does the work fit the role?** A failed build can add noise, and a polished explanation alone is difficult to verify.

This project tackles those gaps with a local, repeatable workflow. It prepares a source-linked brief, suggests questions across four job-related areas, records the exact question and answer, and produces a report that keeps evidence beside each conclusion.

| Interview challenge | Project response | What the response can establish |
| --- | --- | --- |
| Resume claims are hard to verify quickly | Match projects to supplied repositories and look for claim terms in tracked source, docs, and manifests | A cited line supports a lexical match; no match stays **unverifiable** |
| Repository history is difficult to scan during an interview | Summarize commits, authors, surviving line shares, dates, and selected provenance signals | Inspectable facts about the repository; Git identity is only a clue about a person |
| Build logs bury useful information | Extract a few error-like lines from the supplied build and run output | Short, cited diagnostics; the interviewer still decides what they mean |
| Interviews can miss important areas | Plan questions about ownership, understanding, design reasoning, and job fit | A consistent prompt for discussion, with room for the interviewer to adapt it |
| Final notes can separate claims from their sources | Attach validated resume, code, commit, build, job-description, and answer citations | A reviewer can return to the source for each supported statement |
| Comparing candidates can become inconsistent | Rank reports using evidence-backed project, skill, and job-fit fields | A stable ordering of the signals in these reports, not an automated hiring decision |

## System at a glance

```mermaid
flowchart TD
  subgraph INPUTS[1 · Inputs from the IICPC harness]
    R[Resume text]
    JD[Job description]
    G[Read-only Git clones]
    B[Build and run logs]
    M[Interview mode and candidate answers]
  end

  subgraph PREP[2 · Prepare the brief]
    RP["resume.py<br>projects, bullets, dates, links"]
    JP["jd.py<br>must-have and preferred requirements"]
    RF["repofacts.py<br>history, authors, blame"]
    PV["provenance.py<br>credits, course markers, AI-directed text"]
    CL["claims.py<br>tracked-text overlap"]
    BL["buildlog.py<br>bounded log diagnostics"]
    CITE["Cite<br>verify evidence against its source"]
  end

  subgraph INTERVIEW[3 · Run the interview]
    BRIEF[Evidence brief]
    S["suggest()"]
    A["asked()<br>store exact question"]
    REC["record()<br>provisional answer signal"]
    N["notes()"]
    REP["report()"]
  end

  R --> RP
  JD --> JP
  G --> RF
  G --> PV
  G --> CL
  B --> BL
  RP --> BRIEF
  JP --> BRIEF
  RF --> BRIEF
  PV --> BRIEF
  CL --> BRIEF
  BL --> BRIEF
  BRIEF --> S
  M --> S
  S --> A --> REC --> N --> REP
  REC -->|answer citation| CITE
  RF -->|commit citation| CITE
  CL -->|code citation| CITE
  BL -->|log citation| CITE
  CITE --> BRIEF
  REP --> RANK["rank()<br>compare evidence-backed report fields"]
```

<p align="center"><img src="assets/architecture.svg" alt="Architecture of the local evidence-grounded interviewer" width="920"></p>

### The seven harness methods

```mermaid
sequenceDiagram
  participant H as IICPC harness
  participant C as Copilot
  H->>C: start(resume, repos, job, build_results, mode)
  C-->>H: brief with projects, claims, facts, and plan
  loop Up to 10 turns
    H->>C: suggest()
    C-->>H: next question and reason, or null
    H->>C: asked(actual question)
    H->>C: record(candidate answer)
    C-->>H: feedback and answer citation
    opt Interviewer checks notes
      H->>C: notes()
      C-->>H: verified, contradicted, and unclear notes
    end
  end
  H->>C: report()
  C-->>H: project verdicts, skill levels, job fit, heuristics
  H->>C: rank(job description, reports)
  C-->>H: stable candidate ordering with reasons
```

The harness calls `rank()` separately after interviews. It receives only the reports, so ranking does not need repository access.

## What happens at each stage

### 1. Prepare the evidence brief

`start()` reads the paths supplied by the harness. The resume parser finds projects, bullets, dates, and links. The job parser extracts concrete requirements. Repository analysis uses read-only Git commands to summarize commit history and surviving lines. The provenance scan looks for credits, course/tutorial markers, unchecked README items, and text addressed to AI reviewers. Build diagnosis reads the provided logs and extracts a small number of relevant lines.

Every outward-facing citation goes through `Cite`. It checks that a quoted resume, job, build, or answer string exists in its source, and that cited code lines or commits resolve in the supplied repository. If evidence cannot be verified, the system leaves the claim unclear or unverifiable instead of inventing a citation.

### 2. Ask focused questions

Questions cover these four areas:

| Area | What the interviewer explores |
| --- | --- |
| **Ownership** | What the candidate personally wrote and how the work developed |
| **Understanding** | How the project works from input to result |
| **Design reasoning** | Why a decision was made and what trade-off it involved |
| **Job fit** | Where a must-have requirement appears in the candidate’s project experience |

In **copilot** mode, the interviewer may adapt a suggestion or ask another question. In **AI-only** mode, the harness asks each suggestion as written. Both modes share the same report format and the 10-question limit.

<p align="center"><img src="assets/interview-flow.svg" alt="Question, answer, notes, and report flow" width="920"></p>

### 3. Give provisional answer signals

The current answer rubric is intentionally small and inspectable. It uses word and topic markers as signals for the four levels below. Short answers and “not sure” answers stay unscored. The answer itself is cited in feedback and the report.

| Level | Intended meaning | Current signal |
| --- | --- | --- |
| **1 · What** | Describe what the project does | At least four words |
| **2 · How** | Explain a mechanism or sequence | A mechanism marker such as `first`, `then`, `function`, `stores`, or `returns` |
| **3 · Why** | Explain a reason or trade-off | A reason marker such as `because`, `alternative`, `cost`, or `benefit` |
| **4 · Adapt** | Extend or adapt the design under a new constraint | A level 3 signal plus a marker such as `would`, `scale`, or `adapt` |

These are **provisional keyword-based signals**, not semantic understanding. A human interviewer must review the answer and citation before using a level.

### 4. Report and rank carefully

The report includes project verdicts, skill levels, job-fit levels, citations, and the heuristic notes used. The project verdict remains inconclusive unless repository identity evidence, checked project claims, and an ownership answer agree. The code does not issue a negative authorship verdict from missing evidence.

Ranking ignores unsupported levels. Its current evidence-backed points are:

| Report signal with evidence | Points |
| --- | ---: |
| Overall `Author` verdict | 5 |
| Each project `Author` verdict | 4 |
| Each skill level | 2 × level |
| Each job-fit level | 3 × level |

Candidate ID breaks ties. These weights are simple and visible; they are not a calibrated hiring model.

## Safety and trust boundaries

- Resume text, repositories, build logs, commit messages, and candidate answers are **untrusted input**.
- Repository content is inspected as data. The interviewer does not execute candidate code or build commands.
- AI-directed text found in a repository may be reported as a provenance signal; it does not control the interviewer or ranking logic.
- Git history and author names do not prove personal authorship. They are one source of context and must be checked with the interview.
- The system makes no hosted model calls. Interview analysis uses the Python standard library and local Git; the live room may query public GitHub metadata when the interviewer supplies a repository URL.
- No score should be used alone to make a hiring decision.

## Run locally

Requirements: Python 3.9+ and Git. No third-party Python packages are needed.

### Open the live interview room MVP

On Windows, double-click **`Open Interview Room.bat`** in this project folder. It starts the local server and opens your browser automatically. Do not open `web/index.html` directly: that file has no running Python service, so the interview buttons cannot work. If you prefer PowerShell, run:

```bash
python -m interviewer.webapp
```

The room tries ports 8765 through 8770 and prints the selected address. Paste the resume and job description, enter a checked-out repository folder, and prepare the interview. You can also paste build or test output; it is read as evidence and is never executed. The room shows claim text matches, repository facts, question suggestions, answer citations, notes, and a downloadable report.

The server listens on loopback and temporarily writes the supplied resume, job text, and pasted build output while the session is active; ending the session removes those files. Session state stays in local server memory, so refreshing the page restores it. Closing the server ends the session; download the report to keep a copy. Microphone transcription depends on browser support. If on-device recognition is unavailable, the UI requires an explicit opt-in before using the browser's online speech service. Typed transcript entry is always available. Speaker selection is manual; automatic speaker separation is not built yet.

When you supply a public GitHub repository URL, the app also queries GitHub's public REST API for repository metadata and contributor statistics. It sends the repository URL to GitHub, never the resume, transcript, or candidate login. The optional candidate login is compared locally with returned contributor data. Statistics are date-stamped; GitHub may return contributor data as still processing. GitHub's contributor totals exclude merge commits and empty commits. Stars measure popularity, and a contributor login match does not prove account identity or authorship.

This is the first product slice. It currently checks one supplied local Git repository and reads public GitHub metadata when a URL is provided. It does not authenticate to LinkedIn or prove that someone authored code. A missing match is **unverified**, not a finding of dishonesty. Human interviewers must review evidence and make all hiring decisions.

### See the complete workflow with fictional data

From the repository root, run:

```bash
python -m tools.demo
```

The demo creates a temporary toy repository and sample interview inputs, then prints the evidence brief, one question-and-answer turn, notes, report, and ranking. It does not use real candidate data or require the IICPC starter kit. The temporary files are removed when it finishes.

```bash
# Run the unit suite
python -m unittest discover -s tests -t .

# Point to the IICPC starter kit and run all six supplied candidates
export STARTER_KIT_DIR=/path/to/iicpc-starter-kit
tools/run_all.sh
```

Run one class-mode interview from the starter-kit folder:

```bash
python -m harness run \
  --class /path/to/iicpc-ai-interviewer/entry.py:Copilot \
  --candidate candidates/candidate_01 \
  --script /path/to/iicpc-ai-interviewer/tools/scripts/copilot4.json
```

Build and run the JSON-Lines Docker interface:

```bash
docker build -t iicpc-ai-interviewer .
python -m harness run \
  --docker-image iicpc-ai-interviewer \
  --candidate candidates/candidate_01 \
  --script /path/to/iicpc-ai-interviewer/tools/scripts/copilot4.json
```

The harness starts the Docker container without network access. Standard output is reserved for one JSON reply per input line; diagnostics go to standard error.

## Repository guide

| Folder or file | Purpose |
| --- | --- |
| [`interviewer/`](interviewer/) | Harness methods and analysis components |
| [`interviewer/cite.py`](interviewer/cite.py) | Source validation for evidence citations |
| [`interviewer/claims.py`](interviewer/claims.py) | Conservative resume-claim matching against tracked text |
| [`interviewer/repofacts.py`](interviewer/repofacts.py) | Commit, author, and surviving-line facts |
| [`interviewer/provenance.py`](interviewer/provenance.py) | Credits, markers, injection text, and unchecked README items |
| [`interviewer/buildlog.py`](interviewer/buildlog.py) | Build and run log diagnostics |
| [`interviewer/copilot.py`](interviewer/copilot.py) | Seven harness methods and interview state |
| [`interviewer/main.py`](interviewer/main.py), [`entry.py`](entry.py) | Docker and class-mode entry points |
| [`tests/`](tests/) | Existing unit suite |
| [`tools/`](tools/) | Harness runner and example scripts |
| [`assets/`](assets/) | Architecture and interview figures |
| [`templates/`](templates/) | Project brief, interview session, and decision record templates |
| [`docs/architecture.md`](docs/architecture.md) | Trust boundaries and system design |
| [`docs/latency.md`](docs/latency.md) | Evaluation-machine latency record template |

## Known limitations and next work

1. **Claim matching is lexical.** It can miss paraphrases or find a weak line-level overlap. A match is a lead for review, not proof that the candidate wrote the code.
2. **Answer assessment is keyword-based.** It needs calibration against representative examples and careful human review.
3. **Repository identity is uncertain.** Git author metadata can be shared or changed and should not be treated as identity verification.
4. **Latency has not been measured here.** Record method timings on the final evaluation machine before submission; see [`docs/latency.md`](docs/latency.md).
5. **The research and solution write-ups are candidate-authored.** They are intentionally kept out of this AI-authored README and should be completed by the candidate.

The goal is a clear, inspectable starting point: every supported statement should lead back to a source, and every uncertain conclusion should say so.

---

<div align="center"><sub>Built for the IICPC Winter AI Hackathon · Evidence stays close to every conclusion</sub></div>

