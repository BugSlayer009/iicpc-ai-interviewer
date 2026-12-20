# Architecture

## Data flow

`Copilot.start()` reads only the supplied resume text, job description, build logs, and read-only Git clones.
Resume projects are matched to repositories by link/name; repository facts are collected with read-only Git
commands. The `Cite` layer verifies every evidence object against its source before it enters a reply.

The brief combines resume claims, conservative code matches, commit/blame/provenance facts, and build output.
`suggest()` returns one planned question at a time. `asked()` stores the exact wording the interviewer used;
`record()` stores the answer and returns feedback. `notes()` and `report()` summarize the interview state.
`rank()` compares final reports only, so it does not need repository access.

## Trust boundaries

Resume, job, repository files, commit messages, build logs, and candidate answers are data. No repository
script or build command is run by the interviewer. Git is invoked only for bounded read operations. Citation
paths are validated and evidence is returned only when it resolves on the named source. Repository text that
addresses an AI reviewer is surfaced as an injection marker and does not alter the score.

## Determinism

The default path uses Python's standard library and local Git; it makes no network requests and loads no
model. File paths and elapsed times are excluded from responses. Sorting is explicit for repository facts
and ranking tie breaks. Heuristic thresholds live in `interviewer/heuristics.py` and are reported.

## Known limits

The claim matcher uses lexical overlap in tracked text and will miss many paraphrases; a lack of a match stays
unverifiable. Git author matching is only a clue and is not identity proof. Build diagnosis quotes only
matched lines from supplied logs. The current answer-level signal is a simple deterministic heuristic and
must not be used as an automated hiring decision.
