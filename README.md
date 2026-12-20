# IICPC AI Interviewer

### Evidence first. Better questions. Clearer decisions.

An offline, deterministic interviewer that connects resume claims to code, repository history, and build evidence—then turns that evidence into a structured technical conversation.

![Python 3.11](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white) ![Offline](https://img.shields.io/badge/runtime-local%20only-11A683)

## How a session works

```mermaid
flowchart LR
    A[Resume + job description] --> B[Project and requirement parser]
    C[Read-only Git repositories] --> D[History, code and provenance facts]
    E[Build and run logs] --> F[Build diagnosis]
    B --> G[Evidence brief]
    D --> G
    F --> G
    G --> H[Focused interview questions]
    H --> I[Candidate answers]
    I --> J[Notes and provisional skill signals]
    J --> K[Evidence-backed report]
    K --> L[Deterministic candidate ranking]
```

<p align="center"><img src="assets/architecture.svg" alt="Local inputs flow through fact extraction and citation checks into interview and report" width="900"></p>
<p align="center"><img src="assets/interview-flow.svg" alt="Interview flow from brief through question, answer, notes, and report" width="900"></p>
<p align="center"><img src="assets/evidence-pulse.svg" alt="Animated source checked badge" width="340"></p>

**What makes it different:** evidence is source-checked, unknown stays unknown, repository content is untrusted, and no candidate code is executed. Answer levels are provisional signals for a human reviewer, not an automated hiring decision.

## Interview assessment

Answers are tied to the exact question recorded by `asked()`. A compact deterministic rubric maps an answer to levels 1–4 using markers for what the project does, how it works, why a choice was made, and how it could adapt. Short or uncertain answers stay unscored. Every provisional level cites the candidate answer. The report keeps authorship inconclusive unless repository identity evidence, checked project claims, and an ownership answer agree. Ranking counts only report fields that carry evidence, then uses candidate ID for ties.

## Project map

| Path | What it is |
|---|---|
| `entry.py` | file the harness loads in class mode (keeps imports working) |
| `interviewer/cite.py` | **Step 1**: creates and verifies every piece of evidence (resume, job description, build, answer, code, commit) |
| `interviewer/copilot.py` | the seven harness methods and deterministic interview state |
| `interviewer/claims.py` | conservative claim-to-code matching |
| `interviewer/buildlog.py` | bounded build/run log diagnosis with source-checked excerpts |
| `interviewer/resume.py` | **Step 2**: projects, bullets, periods, links, candidate name and handles |
| `interviewer/repofacts.py` | **Step 3**: commits, authors, line shares (git blame), identity matching |
| `interviewer/provenance.py` | **Step 3**: other authors, removed credits, course markers, injected text (with the commit that added it), unchecked README items |
| `interviewer/brief_facts.py`, `heuristics.py` | facts become brief statements; all thresholds in one file |
| `interviewer/jd.py` | baseline job description requirements |
| `tools/facts_report.py` | prints the Step 3 facts for every sample repository |
| `interviewer/main.py` | stdin/stdout JSON-lines loop used by Docker |
| `Dockerfile` | pinned base image (same as the kit's example), git installed |
| `tests/` | 39 unit tests (`python3 -m unittest discover -s tests -t .`) |
| `tools/run_all.sh` | runs the real harness on all six candidates in both modes, repro, and ranking |
| `assets/` | architecture and interview flow figures, plus a small animated SVG |
| `templates/` | project brief, interview session, and decision record templates |
| `.github/ISSUE_TEMPLATE/` | bug report and feature request forms |
| `docs/` | architecture and latency notes; candidate-authored research and solution files are kept separate |

## Run it

```
python3 -m unittest discover -s tests -t .                       # unit tests

# the harness needs the starter kit; point to it:
export STARTER_KIT_DIR=/path/to/starter-kit
tools/run_all.sh                                                  # all candidates, both modes, repro, rank

# one run by hand
cd $STARTER_KIT_DIR
python3 -m harness run --class /path/to/this/repo/entry.py:Copilot \
        --candidate candidates/candidate_01 --script /path/to/this/repo/tools/scripts/copilot4.json

# Docker (needs Docker; the harness starts the container with no network)
docker build -t submission .
python3 -m harness run --docker-image submission --candidate candidates/candidate_01 \
        --script /path/to/this/repo/tools/scripts/copilot4.json
```

Python 3.9 or newer. No third-party packages.

## Rules this code follows

- Evidence is created only by `Cite`, which checks it against the real source; it returns `None` otherwise.
- No path, timestamp or timing appears in any reply (repro compares replies exactly).
- Standard output carries replies only; logs would go to standard error.
- Nothing from a repository is ever executed; git is only read.
- Candidate repositories and build output are untrusted data. They are never interpreted as instructions.
- All decision logic runs offline with the Python standard library and local git.

## Project structure and limits

See [the architecture notes](docs/architecture.md), [project brief template](templates/project-brief.md),
and [interview session template](templates/interview-session.md). This submission favors stable,
explainable rules over a hosted model call. Keyword overlap can miss paraphrases and answer levels are
provisional signals rather than a substitute for interviewer judgment. Refresh [the latency record](docs/latency.md)
on the final evaluation machine.