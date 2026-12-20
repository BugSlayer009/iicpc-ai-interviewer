# Live interview room plan

## Product intent

Give an interviewer a quiet evidence assistant beside the conversation. Keep the spoken question and answer, the candidate's supplied claims, and the source material available in one reviewable session. The interviewer remains responsible for interpretation and hiring decisions.

## Build stages

1. **Live room shell (in progress).** Local browser UI, candidate/resume/job/repository setup, explicit speaker selection, typed transcript, optional browser speech recognition with a consent disclosure, question suggestions from the existing copilot, citations, and report export.
2. **Source-backed candidate profile (in progress).** The live room reads public GitHub repository metadata and contributor stats from the official API when a candidate supplies a repository URL. The display includes stars, forks, watchers, open issues + pull requests, recent push date, contributor totals, and an optional login count. Stars and forks are popularity/context signals, while commits and authorship need separate, carefully worded evidence. Preserve fetch date and source URL. A public profile or link alone does not prove that the candidate controls the account. LinkedIn is not fetched.
3. **Claim review.** Split each resume statement into checkable claims. Show `text match`, `not found in supplied sources`, or `conflicting evidence`, with quotations and links. Keep those states distinct; absence of a source never proves a false claim.
4. **Question support.** Suggest project-specific and job-related technical, ownership, trade-off, debugging, and situational questions. A leadership question can explore a concrete past or hypothetical situation; the assistant must not infer a stable leadership trait from a short answer.
5. **Interviewer report.** Organize transcript excerpts, source citations, unanswered claims, and interviewer notes into a concise report. No candidate ranking or automatic hire/reject recommendation.
6. **Privacy and quality.** Add explicit session consent, local or explicitly selected transcription providers, retention controls, transcript correction, and evaluation against representative examples before relying on answer-level signals.

## What the first slice does

- Reads the pasted resume and job description and one local Git checkout through the existing `Copilot` class.
- Reads one public GitHub repository metadata record and its contributor statistics when the candidate supplied a repository URL and network access is available.
- Captures each transcript segment after the interviewer selects `Interviewer` or `Candidate`.
- Saves the actual question and candidate response to the copilot and surfaces its existing citations and notes.
- Exports the current report and the browser's transcript as JSON when the interviewer asks.

It does not yet diarize speakers, stream audio into the Python process, query LinkedIn, estimate job performance, or decide whether a candidate is truthful. Browser speech recognition is optional: browser support and processing location vary, so the UI explains the online-service opt-in and offers typed entry.

## Integration and evidence rules

- GitHub stars measure repository popularity, not code quality, candidate ownership, or candidate skill.
- Commit author metadata and profile handles are clues that require corroboration; they are not identity verification.
- LinkedIn data should be supplied through a user-authorized profile/export or a supported official integration. Do not scrape behind login or treat a profile's existence as proof of a resume claim.
- Every factual claim in the final report needs a source citation or an explicit `not verified` label.
- Interview answers should be quoted accurately and tied to the exact question. Behavioral signals are notes for human review, not personality or future-performance predictions.

