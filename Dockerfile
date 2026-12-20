# Same pinned base image as the kit's example (tag and digest). git is needed to read repositories.
FROM python:3.11.18-slim-trixie@sha256:7032841967d07aa3353905945dc186901c89b6b319c61425f4439f677a4a8a34

RUN apt-get update \
    && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY interviewer /app/interviewer

# stdin/stdout JSON lines; no network; data mounted read-only at /data. No Python packages to pin.
ENTRYPOINT ["python", "-m", "interviewer.main"]
