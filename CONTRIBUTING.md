# Contributing

Thanks for helping improve the IICPC AI Interviewer. The project is a local-first evidence assistant for human interviewers; changes should keep its sources inspectable and its uncertainty visible.

## Before changing code

1. Read the [README](README.md), [architecture guide](docs/architecture.md), and [live room scope](docs/live-room-plan.md).
2. Open an issue or describe the behavior and proposed change in the pull request. For a bug, include a minimal fictional example and the expected result.
3. Do not include real resumes, candidate transcripts, private repository clones, access tokens, or other personal data in issues, tests, screenshots, or fixtures.

## Development setup

Requirements are Python 3.9+ and Git. The project has no third-party Python dependencies.

```bash
python -m unittest discover -s tests -t .
python -m tools.demo
```

For the browser room, run `python -m interviewer.webapp` and open the loopback URL it prints. Use fictional text and a disposable local repository while testing.

## Change expectations

- Add or update a focused test for behavior changes. Tests should use fictional data and temporary Git repositories.
- Keep repository inspection read-only. Never execute a candidate repository's scripts or build commands.
- Route evidence through `Cite`; do not fabricate quotes, line ranges, commit IDs, or source URLs.
- Preserve the distinction between an unverified claim and a disproved claim.
- Treat answer levels and history/provenance flags as provisional signals. Do not add automated hiring decisions or personality predictions.
- Escape user-provided values by using DOM APIs and `textContent`; avoid injecting them as HTML.
- Update the README or architecture docs when routes, data retention, network behavior, heuristics, or setup instructions change.
- Do not claim a benchmark without documenting the machine, image, dataset, repetitions, and measurement method.

## Pull request checklist

- [ ] The change is described in terms of user-visible behavior and implementation.
- [ ] Relevant tests pass locally.
- [ ] Documentation matches actual behavior.
- [ ] No personal data or credentials are included.
- [ ] Any new heuristic explains its source, threshold, and limitations.

## License

The repository has no `LICENSE` file yet. Until the owner chooses and adds a license, do not assume that code contributions grant permission to use or redistribute the project.

