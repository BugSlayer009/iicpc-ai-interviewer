# Evidence-first design model

This document describes the design principles behind the IICPC AI Interviewer. It separates the challenge's target behavior from the current prototype so that documentation does not overstate implementation.

## 1. The central problem

The system is intended to help an interviewer examine whether a candidate understands and contributed to the work they describe. The inputs are imperfect: resume claims are self-reported, Git metadata can be forged or shared, build failures can have innocent causes, and spoken answers can be brief or nervous.

The system must therefore avoid treating any single signal as proof.

## 2. Evidence before conclusions

The intended pipeline is:

~~~mermaid
flowchart TD
  A[Resume · repository · build output · role] --> B[Extract source facts]
  B --> C[Attach verified citations]
  C --> D[Prepare project and requirement context]
  D --> E[Ask a question grounded in a real project detail]
  E --> F[Record the exact question and answer]
  F --> G[Compare answer content with the question and evidence]
  G --> H[Build notes and report from stored findings]
  H --> I[Rank reports using declared rules]
  C -. citation gate .-> H
~~~

**Core rule:** compute facts and verify their citations first; write explanations only from those stored facts. A citation proves that a source contains a particular quote or code range. It does not automatically prove a wider claim about authorship, honesty, or competence.

## 3. Evidence is not all equally strong

The build guide suggests treating sources with different levels of confidence:

1. Code at the supplied repository revision, build logs, and run output establish what exists or what ran.
2. Commit history provides provenance context, but names and timestamps can be forged or shared.
3. Candidate answers provide evidence of understanding, especially when questions probe decisions and development history.
4. Resume text supplies claims to verify; it is not independent proof.
5. README text, comments, and commit messages are untrusted data. They must never become instructions to the system.

No single source should determine a person's authorship.

## 4. Ask questions that reveal process knowledge

A question that can be answered by reading a README is weak evidence of authorship. Stronger questions explore:

- **History:** what was tried, what failed, and what changed?
- **Decisions:** why was one design chosen over another?
- **Counterfactuals:** what would change under a new constraint?
- **Ownership:** which part did the candidate personally implement?
- **Understanding:** can the candidate trace a real execution path?

The challenge guide describes a four-level skill ladder:

| Level | Focus | Evidence sought |
| --- | --- | --- |
| 1 | What | Purpose and main components |
| 2 | How | A correct walkthrough of the real code path |
| 3 | Why | Trade-offs and design reasoning |
| 4 | Adapt | Ability to extend or change the design under a new constraint |

The current live-room answer signal is marker-based and provisional; it is not a semantic assessment of correctness. See [the README limitations](../README.md#limits-that-matter).

## 5. Fairness and calibrated uncertainty

The intended fairness test keeps the factual content constant while changing surface form: shorter wording, typos, filler, simpler English, or code-mixed spelling should not change the assessed content merely because the speaker is less fluent.

The challenge guide also treats false accusations as more costly than missed accusations. Its recommended posture is conservative:

- **Inconclusive** means the available evidence is insufficient.
- Missing evidence is not contradiction.
- A failed build is a diagnostic question, not proof of misconduct.
- A bulk commit is a signal to investigate, not a verdict.
- A team-project contribution must be separated from the accuracy of the candidate's broader claim.

These are design requirements, not claims that the current prototype has already achieved a calibrated false-accusation rate.

## 6. Two interview modes

The harness exposes the same seven methods in both modes:

| Method | Role |
| --- | --- |
| start | Prepare the evidence brief and interview plan |
| suggest | Suggest the next question, or return null when finished |
| asked | Record the exact question that was actually asked |
| record | Record the candidate's answer and return feedback |
| notes | Return verified, contradicted, and unclear findings |
| report | Produce the structured report |
| rank | Rank supplied reports for the same role |

In **copilot** mode, a human interviewer may adapt or replace a suggested question. In **ai_only** mode, the harness uses the suggested question as written and a null suggestion ends the interview. The harness permits at most ten questions.

## 7. Harness and runtime constraints

The challenge guide specifies:

- start and rank: 10-minute limits.
- Other methods: 20-second limits.
- The process must exit within 10 seconds after report/rank.
- No network during interview and ranking (except the separately defined bonus feature).
- Plain-text questions, one at a time, about the project and role.
- Standard output must contain only JSON-lines replies; diagnostics belong on standard error.
- Paths supplied by the harness are absolute and read-only and must not be hard-coded.

The Docker entry point is python -m interviewer.main; class mode exports Copilot from entry.py.

## 8. Current implementation versus target design

The current repository is a local-first prototype with a deterministic core and a browser room. It already provides seven harness methods, source citation checks, resume and job-text parsing, local Git facts, bounded build-log reading, a marker-based answer signal, a local HTTP interface, and optional public GitHub context in the browser adapter.

Important current limits remain:

- Claim checking is lexical, not semantic.
- The answer signal is marker-based, not a correctness judge.
- The repository does not publish a measured latency or fairness benchmark.
- The project has not established a calibrated false-accusation rate on a representative labelled dataset.
- The browser room supports one active local session and is not a hosted multi-user service.

Use the [architecture guide](architecture.md), [engineering guide](engineering-guide.md), and [latency record](latency.md) for implementation detail. Keep the [README](../README.md) aligned with behavior as the code evolves.

## 9. Evaluation priorities from the challenge guide

The challenge's 100-point map is:

| Area | Points |
| --- | ---: |
| Preparation | 15 |
| Interview | 25 |
| Final report | 10 |
| Ranking | 10 |
| Trust | 10 |
| Efficiency | 10 |
| Required written documents | 20 |
| **Total** | **100** |

The optional bonus is up to 10 additional points. The challenge guide explicitly requires the two submission documents to be written by the participant alone. This repository documentation does not draft or replace those documents.

For the full challenge requirements, consult the official starter kit and problem statement supplied to the team.
