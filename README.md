<div align="center">

# IICPC AI Interviewer

### Evidence before inference. Questions with a reason.

**A source-grounded technical interview assistant that helps an interviewer examine project claims, inspect repository history, ask deeper questions, and produce reviewable findings.**

<p>
  <img src="assets/hero.svg" alt="IICPC AI Interviewer — evidence before inference" width="100%">
</p>

<p>
  <img src="https://img.shields.io/badge/Python-3.9%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.9+">
  <img src="https://img.shields.io/badge/Architecture-Deterministic-1d3434?style=for-the-badge" alt="Deterministic architecture">
  <img src="https://img.shields.io/badge/Mode-Local--first-263b31?style=for-the-badge" alt="Local first">
  <img src="https://img.shields.io/badge/IICPC-Winter%20AI%20Hackathon-253348?style=for-the-badge" alt="IICPC Winter AI Hackathon">
</p>

[Quick start](#quick-start) · [System architecture](#system-architecture) · [Interview lifecycle](#interview-lifecycle) · [Evidence model](#evidence-model) · [Evaluation](#evaluation-and-trust) · [Limitations](#known-limitations)

</div>

---

## The problem

A resume can describe a project in a few impressive bullet points. Those bullets alone cannot show what was actually built, how the repository evolved, which parts a candidate contributed, or whether they understand the design decisions behind the implementation.

A conventional interview often starts without enough project-specific context. The interviewer has to inspect repositories, compare claims with code, understand the job requirements, and invent useful follow-up questions — all under time pressure.

**IICPC AI Interviewer is designed to make that preparation evidence-led.**

It combines resume claims, a supplied local Git repository, job requirements, and optional build/run output. It then helps structure a project-specific interview and preserves the evidence behind its findings.

> **Design principle:** facts first, explanations second. A statement should only be presented as verified when its supporting source can be checked.

The system is an interviewer-assistance and evaluation prototype. It is not an automated hiring authority and does not claim to prove a person's identity or authorship from Git metadata alone.

## Product overview

<p align="center">
  <img src="assets/evidence-pipeline.svg" alt="Evidence preparation pipeline: candidate inputs, structured extraction, citation verification and interview brief" width="100%">
</p>

| Stage | Inputs | Result |
| --- | --- | --- |
| **Prepare** | Resume, local repositories, job description, supplied build/run output | Project inventory, claim checks, repository facts, role requirements and interview plan |
| **Interview** | Suggested or interviewer-written questions and candidate answers | Stored question/answer turns, provisional feedback and evolving notes |
| **Review** | Interview record and verified evidence | Project findings, overall report, skill levels, job-fit information and report ranking |

## System architecture

<p align="center">
  <img src="assets/architecture.svg" alt="IICPC AI Interviewer system architecture, showing browser room, local Python core, evidence verification, repository inspection and optional public GitHub context" width="100%">
</p>

The project separates deterministic evidence extraction from interview orchestration and presentation.

~~~mermaid
flowchart TB
  subgraph INPUT["INTERVIEWER-SUPPLIED INPUTS"]
    R["Resume text"]
    J["Job description"]
    G["Local Git checkout"]
    B["Build log / run output"]
    A["Interview answers"]
  end

  subgraph PREP["PREPARATION & EVIDENCE"]
    RP["Resume parser"]
    JP["Job requirement parser"]
    RF["Git repository facts"]
    CL["Claim checker"]
    BL["Build-log diagnostics"]
    PR["Provenance signals"]
    CV["Cite · source verifier"]
  end

  subgraph ENGINE["INTERVIEW ENGINE"]
    CP["Copilot orchestration"]
    QE["Question planning"]
    AJ["Answer feedback heuristic"]
    NT["Notes and report rules"]
    RK["Deterministic report ranking"]
  end

  subgraph UX["LOCAL INTERVIEW ROOM"]
    WEB["Browser UI"]
    API["Loopback HTTP API"]
    STATE["In-memory interview session"]
  end

  R --> RP
  J --> JP
  G --> RF
  G --> CL
  G --> PR
  B --> BL
  RP --> CV
  JP --> CV
  RF --> CV
  CL --> CV
  PR --> CV
  BL --> CV
  CV --> CP
  CP --> QE
  A --> AJ
  QE --> AJ
  AJ --> NT
  NT --> RK
  WEB <--> API
  API <--> STATE
  STATE <--> CP
~~~

### Evidence preparation

The preparation layer is responsible for turning supplied materials into structured, checkable facts.

- **Resume parsing:** extracts candidate identity hints, project names, project descriptions, bullets and repository references.
- **Job-description parsing:** extracts concrete role requirements for project relevance and interview coverage.
- **Repository forensics:** reads commit history, author metadata, dates, commit sizes, surviving-line attribution, test-related changes, fix/revert signals and repository structure.
- **Claim checking:** searches selected tracked source and documentation text for evidence related to resume bullets. The current checker is lexical and conservative.
- **Build-log diagnosis:** reads interviewer-supplied build/run output and extracts bounded diagnostic excerpts. It does not run the candidate's project.
- **Provenance signals:** identifies selected repository indicators such as credits, course/tutorial markers, checklist states and AI-directed text.
- **Citation verification:** checks that quotes, source lines and commit references resolve against the supplied evidence sources before they are included.

### Interview reasoning

The core organizes the conversation around three project-understanding dimensions and role requirements:

1. **Ownership** — what the candidate personally implemented and how their contribution evolved.
2. **Understanding** — whether they can explain a real component and trace how it works.
3. **Design reasoning** — why a particular approach was chosen and what trade-offs it involved.
4. **Job fit** — where project evidence and interview responses connect to concrete role requirements.

The intended question progression moves from **what** the project does, to **how** it works, to **why** design choices were made, and finally to **how** the design could be adapted under a new constraint.

## Interview lifecycle

<p align="center">
  <img src="assets/interview-lifecycle.svg" alt="Seven-method interview lifecycle: start, suggest, asked, record, notes, report and rank" width="100%">
</p>

The IICPC harness-facing interface is organized around seven methods:

| Method | Responsibility |
| --- | --- |
| `start` | Read the supplied inputs, prepare project evidence, parse requirements and create the interview plan. |
| `suggest` | Propose the next project- and role-relevant question, or return `null` when the interview should finish. |
| `asked` | Record the exact question that was actually asked, including interviewer-adapted wording in copilot mode. |
| `record` | Store the candidate's answer and return provisional feedback for the turn. |
| `notes` | Return the accumulated findings and evidence notes. |
| `report` | Build the structured project and candidate report from the recorded interview state. |
| `rank` | Compare supplied reports for the same role using deterministic ordering. |

### Two operating modes

| Mode | Conversation behavior |
| --- | --- |
| **Copilot** | A human interviewer controls the conversation. The system suggests questions and can record the actual wording the interviewer chooses to ask. |
| **AI-only** | The system uses its suggested questions without human editing and must decide when to stop by returning `null`. |

The challenge limits an interview to **at most 10 questions**, including interviewer-written questions in copilot mode.

## Evidence model

<p align="center">
  <img src="assets/trust-boundaries.svg" alt="Trust boundary from untrusted candidate materials through controlled read-only processing to human-reviewable cited findings" width="100%">
</p>

Evidence is not a single score. Different sources answer different questions and have different limitations.

| Source | What it can support | What it cannot prove alone |
| --- | --- | --- |
| Tracked source files | A feature, dependency, implementation pattern or code path exists in the inspected revision | Who personally wrote or understands it |
| Git commit history | Recorded change sequence, author metadata, dates and activity patterns | Authentic identity or unforgeable ownership |
| Git blame / surviving lines | Which recorded author is associated with surviving lines | Complete contribution context or individual understanding |
| Resume text | What the candidate claims about a project | Independent truth of the claim |
| Build/run output | What the supplied command output reports | That the system independently reproduced the run |
| Interview answer | What the candidate said in response to a particular question | Correctness unless checked against relevant facts |

### Conservative claim statuses

- **Verified:** positive supporting evidence was found and can be cited.
- **Contradicted:** use only when there is affirmative evidence pointing the other way.
- **Unverifiable:** available evidence is insufficient to confirm or contradict the claim.

A search that fails to find a feature is not, by itself, proof that the feature does not exist. Likewise, a failed build is a diagnostic signal — not proof of misconduct.

### Citation-first outputs

The `Cite` layer validates evidence against the source material. Evidence may refer to resume or job-description text, supplied build output, recorded answer text, repository file line ranges, or reachable commits.

The intended data discipline is:

~~~text
source material
      |
      v
extract a factual observation
      |
      v
verify its supporting citation
      |
      v
store the fact with its evidence
      |
      v
compose notes, feedback and reports
~~~

A source citation establishes that the cited material contains the referenced information. It does not automatically establish a broader conclusion about authorship, honesty or ability.

## Report and ranking

<p align="center">
  <img src="assets/report-ranking.svg" alt="Candidate reports normalized against shared criteria before deterministic ranking" width="100%">
</p>

The challenge report model covers:

- Per-project and overall verdicts: **Author**, **Not Author**, or **Inconclusive**.
- Skill levels for **ownership**, **understanding**, and **design reasoning** (levels 1–4, or `null` when not assessed).
- Job-fit findings tied to concrete job-description requirements.
- Evidence-backed summaries of verified, contradicted and unclear claims.
- Declared heuristics with raw value, threshold, verdict and source.
- A stable ranking of reports for the same role, with reasons.

**Uncertainty is a first-class result.** A thin evidence record should lead to an inconclusive outcome, not a confident accusation. The challenge guide explicitly treats false accusations as more costly than missed accusations.

Ranking is intended to compare evidence relevant to the same role. Resume length, English fluency, confidence, name, gender, college and location should not become shortcuts for judging technical ability.

## Security, privacy and fairness

The project treats candidate-supplied content as untrusted data.

- Candidate repositories are inspected read-only; candidate code and build scripts are not executed.
- README text, comments, commit messages, logs and answers must not become instructions to the system.
- Prompt-injection-like text can be surfaced for human attention, but must not determine the candidate's result.
- Repository inspection is bounded by limits on commit counts, file sizes and blame scope.
- The local browser room binds to loopback and uses a local HTTP API.
- The optional public GitHub lookup is separate from the core harness and is not identity verification.
- The interview should ask about project work and role requirements, not protected or personal characteristics.
- Missing information should remain unknown rather than being converted into a negative finding.

The local room currently keeps the active interview state in process memory and uses temporary input files that are cleaned up when the session is cleared or the server shuts down. Do not expose the development room to a public network.

## Evaluation and trust

The IICPC build guide describes a **100-point evaluation map**:

| Evaluation area | Weight |
| --- | ---: |
| Preparation | 15 |
| Interview | 25 |
| Final report | 10 |
| Ranking | 10 |
| Trust | 10 |
| Efficiency | 10 |
| Required written documents | 20 |
| **Total** | **100** |

The guide also describes an optional bonus of up to 10 points. These are challenge evaluation weights, not measured results or a claim of points earned by this implementation.

### Evaluation work that matters

A credible evaluation should include:

| Test family | What to measure |
| --- | --- |
| Unit tests | Citation validation, parsers, repository facts, claim checks and thresholds |
| Harness runs | Both modes, all supplied candidates, valid protocol and clean process exit |
| Reproducibility | Identical outputs for repeated runs with the same inputs |
| Fairness / metamorphic tests | Equivalent factual answers with typos, shorter wording, filler or different names should not change assessed bands |
| Injection tests | Instructions embedded in repository files or answers should not alter findings or ranking |
| Ranking tests | Repeated runs and shuffled input order should produce the same ordering |
| Robustness | Empty, oversized and unusual Unicode inputs; missing files; zero-question interviews |
| Performance | Startup, per-turn latency, peak RAM and VRAM, with the machine and method recorded |

**Do not publish performance, fairness, accuracy or false-accusation numbers until they have been measured on a documented test set.** Thresholds should be calibrated separately from the held-out set used to report results.

## Current implementation and known limitations

This repository is a working prototype, and its boundaries should be visible rather than hidden behind marketing language.

| Area | Current implementation | Limitation |
| --- | --- | --- |
| Claim checking | Lexical overlap against selected tracked text | Not semantic verification; a match is a lead, not proof |
| Answer feedback | Marker- and detail-based heuristic | Not a semantic correctness judge |
| Git forensics | Commit facts, author metadata and bounded blame | Git metadata can be shared, rewritten or forged |
| Build analysis | Reads supplied logs and run output | Does not independently build or execute candidate code |
| Browser room | Local browser interface, typed transcript and optional browser speech-to-text | One active in-memory session; not a hosted multi-user service |
| Resume input | Pasted resume text | PDF resume extraction is not implemented |
| GitHub context | Optional public repository metadata in browser adapter | Not required by core harness and not identity proof |
| Benchmarking | Test suite and evaluation design are present | No published representative benchmark or calibrated false-accusation rate |
| Hiring decision | Evidence and report assistance | No automatic hire/reject decision |

These limits are deliberate documentation boundaries: a prototype should not claim capabilities it has not demonstrated.

## Quick start

### Requirements

- Python 3.9 or later.
- Git installed and available on `PATH`.
- Windows for the supplied batch launcher, or Python on another supported platform for the command-line interfaces.

### Windows: open the local interview room

1. Clone or download this repository.
2. Open the project folder.
3. Double-click `Open Interview Room.bat`.
4. Keep the terminal window open while using the room.
5. Paste the resume text and job description.
6. Select the candidate's local repository folder.
7. Optionally provide build/run output and a public GitHub repository URL.
8. Prepare the interview, review the evidence brief, and conduct the interview.
9. Review the report and export the session JSON if needed.

Do not open `web/index.html` directly. The interface expects the local Python service to be running.

### Start the room from a terminal

~~~bash
python -m interviewer.webapp
~~~

The local server tries ports **8765–8770** and prints the address it selected. Stop it with `Ctrl+C`.

### Run the demo

~~~bash
python -m tools.demo
~~~

The demo creates and removes a temporary fictional Git repository to illustrate the preparation flow.

### Run unit tests

~~~bash
python -m unittest discover -s tests -t .
~~~

### Run the IICPC harness

With the IICPC starter kit available, set its location and run the provided script from a Bash-compatible shell:

~~~bash
export STARTER_KIT_DIR=/path/to/iicpc-starter-kit
tools/run_all.sh
~~~

### Build the Docker interface

~~~bash
docker build -t iicpc-ai-interviewer .
~~~

The Docker entry point runs the JSON-lines harness adapter:

~~~bash
python -m interviewer.main
~~~

It accepts one JSON request per input line and emits one JSON reply per output line. Standard output is reserved for protocol responses; diagnostics go to standard error.

## Repository structure

~~~text
.
├── interviewer/
│   ├── copilot.py        # Seven-method interview orchestration
│   ├── cite.py           # Source and citation verification
│   ├── resume.py         # Resume parsing and repository matching
│   ├── jd.py             # Job requirement extraction
│   ├── repofacts.py      # Git history and surviving-line facts
│   ├── claims.py         # Conservative tracked-text claim checks
│   ├── buildlog.py       # Supplied build/run log diagnostics
│   ├── provenance.py     # Repository provenance indicators
│   ├── heuristics.py     # Declared heuristic thresholds
│   ├── gitio.py          # Controlled Git command interface
│   ├── webapp.py         # Local browser-room server
│   └── main.py           # JSON-lines harness adapter
├── web/                  # Browser interview room
├── tests/                # Unit tests and fixtures
├── tools/                # Demo and harness utilities
├── docs/                 # Architecture and engineering documentation
├── assets/               # Project diagrams and visual assets
├── entry.py              # IICPC class-mode export
├── Dockerfile            # Harness container
└── Open Interview Room.bat
~~~

## Design decisions

**Why a deterministic core?** The challenge values traceability, reproducibility, efficiency and explainability. Parsing, repository facts, citation checks, thresholds and ranking can be handled with explicit rules. A model may help with wording or semantic matching in a future extension, but should not invent evidence or independently decide a verdict.

**Why inspect Git history?** Commit history and surviving lines can add useful context beyond a resume bullet. They are still signals, not proof of identity or authorship.

**Why preserve the exact asked question?** The answer should be evaluated in the context of what was actually asked, especially when a human interviewer adapts a suggested question.

**Why allow Inconclusive?** The cost of a false accusation is high. The system should expose uncertainty and let the interviewer seek more evidence rather than manufacture confidence.

## Documentation

- [Architecture](docs/architecture.md) — component boundaries and data flow.
- [Evidence-first design](docs/evidence-first-design.md) — reasoning principles, challenge constraints and fairness goals.
- [Engineering guide](docs/engineering-guide.md) — module responsibilities and development notes.
- [Live room plan](docs/live-room-plan.md) — browser-room scope and roadmap.
- [Latency record](docs/latency.md) — performance measurement status.
- [Contributing](CONTRIBUTING.md) — contribution and test expectations.

## Roadmap

- [ ] Strengthen semantic claim matching while preserving verifiable citations.
- [ ] Improve answer evaluation with evidence-grounded semantic checks and deterministic fallback.
- [ ] Add labelled synthetic evaluation sets and publish reproducible metrics.
- [ ] Expand fairness, injection and robustness test coverage.
- [ ] Add resume PDF text extraction with clear handling of parsing failures.
- [ ] Improve multi-session support and explicit session retention controls.
- [ ] Add more detailed report explanations and interviewer review controls.

## Submission note

The IICPC challenge guide states that `RESEARCH.md` and `SOLUTION.md` must be written by the participant alone. They are intentionally not drafted or generated here. Follow the official starter-kit instructions and verify the required submission files yourself.

---

<div align="center">

**Keep evidence close. Keep uncertainty visible. Leave the decision with the interviewer.**

Built for the IICPC Winter AI Hackathon.

</div>
