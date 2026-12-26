# Test and run record

## Latest local checks

- Unit suite: **54 passed**, **0 failed** with Python 3.15.0a7 on Windows 11.
- Harness: all **six starter-kit candidates** in **copilot and ai_only** mode: **12/12 exit 0**, no validator problems, no warnings.
- Ranking: all six reports built against the same ranking job description; harness exit 0 and every candidate appeared once. The demo script uses placeholder answers, so all six reports were Inconclusive. This confirms formatting and ordering behavior, not hiring accuracy.
- Reproducibility: two class-mode runs for candidate 01 produced identical brief, suggestions, feedback, notes, and report; exit 0.
- Root class entry: `entry.py:Copilot` candidate-01 run passed the harness.
- JSON-lines: an empty report-ranking request produced one JSON reply line and exited cleanly at EOF.
- Ranking unit test: shuffled input yields the same order; Inconclusive ranks above Not Author.

The harness says it checks format, evidence references, and time limits. A clean result is not a correctness score.

## Local latency sample

One isolated class-mode candidate-01 run reported:

| Method | Mean seconds | Maximum seconds |
| --- | ---: | ---: |
| start | 13.866 | 13.866 |
| suggest (3 calls) | 0.000105 | 0.000109 |
| asked (3 calls) | 0.000095 | 0.000112 |
| record (3 calls) | 0.1422 | 0.1510 |
| notes (3 calls) | 0.000170 | 0.000264 |
| report | 0.540 | 0.540 |

This run had no harness time-limit violations. The harness limit is 600 seconds for start and 20 seconds for the other methods. A separate sampled parent-process working set peaked at 23.35 MB; it does not include a complete process-tree peak. The environment reported Windows 11, Python 3.15.0a7, and 8 logical CPUs. This is not the organizer's Linux/T4 environment.

No local language model is loaded, so VRAM use is 0 MB. Docker was not available, so no Docker image, offline container, or T4 measurement is claimed.

## Not covered

- No browser end-to-end test runner is configured; automated frontend control coverage is 0.
- No 14-persona synthetic dataset or truth-label accuracy result exists.
- No broad malformed-input fuzzing, non-English injection suite, or full fairness metamorphic suite exists.
- The local suite does not prove that every function branch is complete.
