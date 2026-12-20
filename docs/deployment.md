# Local container deployment

The web container is a convenience for a single trusted interviewer on the same computer. It is not a hosted or multi-user deployment: there is no login, and interview state is held in memory.

## Start

1. Install Docker Desktop or Docker Engine and Compose.
2. Create a `candidate-repos` folder beside `docker-compose.yml` and put local repository clones inside it.
3. Start the room:

   ```sh
   docker compose up --build
   ```

4. Open `http://127.0.0.1:8765`. Enter a repository path inside the container, such as `/data/my-project`.

The Compose file publishes the port only on host loopback, mounts candidate repositories read-only, runs as an unprivileged user, drops Linux capabilities, uses a read-only container filesystem, and gives `/tmp` a bounded temporary filesystem. The app still processes only one session per process and removes session temp files on stop or shutdown.

## Stop and retain data

Use `docker compose down` to stop the service. Download the JSON report and any recording before stopping. Interview state, notes, and recordings are not persisted by this container setup. The host `candidate-repos` folder is not changed by the app.

## Boundaries

- The app has no authentication and must not be exposed on a public or shared network. The loopback port mapping is intentional.
- HTTPS and reverse-proxy deployment are not configured. Do not place this container behind a public proxy.
- Browser camera, microphone, and speech-recognition capabilities depend on the browser and local secure-context policy.
- There is no database, backup, multi-user isolation, persistent recording storage, or provider transcription configuration.
- Docker build and runtime checks were not run in the development environment because Docker is not installed. The Python test suite and CI are separate checks and do not validate this image.

