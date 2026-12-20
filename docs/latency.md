# Latency record

No benchmark numbers are published yet. Measure the final Docker image on the evaluation machine with the
starter kit's latency output before submission. The harness starts a fresh process for each interview and
allows 10 minutes for `start` and `rank`, and 20 seconds for each other method. Do not infer per-method
latency from a warm local Python process.

Record the machine, image digest, candidate set, mode, repetitions, and median/p95 per method here after
measurement. Keep raw harness latency artifacts outside the submission repo if they contain candidate data.
