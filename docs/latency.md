# Latency record

## Local sample run

One isolated class-mode harness run on candidate 01 in copilot mode reported:

| Method | Mean seconds | Maximum seconds |
| --- | ---: | ---: |
| start | 13.866 | 13.866 |
| suggest (3 calls) | 0.000105 | 0.000109 |
| asked (3 calls) | 0.000095 | 0.000112 |
| record (3 calls) | 0.1422 | 0.1510 |
| notes (3 calls) | 0.000170 | 0.000264 |
| report | 0.540 | 0.540 |

No harness time-limit violations. A separate sampled parent-process working set peaked at 23.35 MB; this does not include a full process-tree peak. The environment was Windows 11, Python 3.15.0a7, 8 logical CPUs. No local language model is loaded; VRAM use is 0 MB.

This is a local sample, not the organizer's Linux/T4 target. The twelve candidate/mode checks were run concurrently and are not used as isolated performance claims. Docker was not installed, so the Docker image and target-machine resource profile were not measured.
