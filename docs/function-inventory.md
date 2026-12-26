# Function inventory snapshot

This snapshot was generated from the Python source tree with the standard-library AST parser. It counts nested functions, class methods, and test helpers as definitions; the test count refers to test functions whose names start with `test_`.

## Counts

- Python files inspected: 28.
- Function definitions: 167 total; 102 outside `tests/` (including the two developer tools) and 65 in test files.
- Test functions: 54. The current unit suite executes all 54.
- Required public harness methods: 7, all present on `interviewer.copilot.Copilot`.
- API routes present: 12.
- Browser-level frontend controls tested automatically: 0.

These counts are source inventory counts, not proof that every definition is complete. The test suite does not exercise every branch of every function. Therefore the project does not claim counts for “fully functional,” “broken,” or “untested” functions as if a name scan could establish those states. The traceability file records known partial and missing behavior.

## Runtime module inventory

| File | Definitions | Definitions found | Purpose and direct dependencies | Test evidence and gaps |
| --- | ---: | --- | --- | --- |
| `interviewer/copilot.py` | 14 | `__init__`, `_reset`, `start`, `_fact_statements`, `_relevance`, `_make_questions`, `suggest`, `asked`, `record`, `_answer_repository_evidence`, `_answer_level`, `notes`, `report`, `rank` | Seven-method state machine; composes resume, claims, Git facts, build diagnosis, citations, requirements, and heuristics. | Baseline + harness tests pass. Fixed questions and marker-based levels remain partial; contradiction/evasive-answer detection and coverage-driven adaptation are missing. |
| `interviewer/cite.py` | 15 | `path_problem`, `_is_int`, `keep`, `Cite.__init__`, `Cite.from_start`, `Cite.resume`, `Cite.job_description`, `Cite.build`, `Cite.build_first`, `Cite.add_answer`, `Cite.answer`, `Cite.file_lines`, `Cite._read_lines`, `Cite.code`, `Cite.commit` | Source validation for resume, role, build, answer, code, and commit evidence; uses `gitio.git`. | Citation unit tests pass. API operations exist as methods; the six requested `cite_*` function aliases do not exist. |
| `interviewer/claims.py` | 5 | `_terms`, `check_claim`, `check_answer`, `_term_similarity`, `_tracked_text_paths` | Conservative tracked-text checks and answer-to-source matching; calls `Cite` and shared heuristics. | Tests cover explicit unchecked TODO, source wins over TODO, unverifiable absence, and a small spelling error. Claim-type-specific checks are incomplete. |
| `interviewer/repofacts.py` | 8 | `_text`, `commit_log`, `_days`, `blame_shares`, `repo_facts`, `_tokens`, `match_identity`, `candidate_share` | Git history, author identity, surviving-line shares, dates, and process markers. | History and provenance tests pass. No full per-file ownership report or all requested content facts. |
| `interviewer/provenance.py` | 6 | `_show`, `_grep`, `introduced`, `_is_other`, `provenance`, `_credit_removed` | Reads README credits, TODOs, tutorial markers, and repository prompt-injection observations. | Fact tests cover selected examples; resume/job/answer injection observation coverage is incomplete. |
| `interviewer/brief_facts.py` | 4 | `_ym`, `_months`, `facts_statements`, nested `add` | Converts Git/provenance/build facts into cited neutral statements. | Tested through history facts and harness; not all statement branches have individual tests. |
| `interviewer/buildlog.py` | 1 | `diagnose` | Parses supplied build/run output and creates cited diagnostics. | Tested through brief/harness. Missing-file history and `.gitignore` root-cause analysis is incomplete. |
| `interviewer/resume.py` | 9 | `_is_heading`, `_name_of`, `parse_projects`, `_slug`, `_canon`, `match_repos`, `parse_period`, `ym`, `parse_identity` | Parses supplied resume text and associates projects with repositories. | Resume/JD tests pass. PDF extraction, broader layouts, concept matching, and structured experience/education extraction are missing. |
| `interviewer/jd.py` | 2 | `_label`, `parse_requirements` | Extracts role requirement bullets. | Tests cover must/nice headings and unlabeled fallback. Synonym-based evidence ranking is missing. |
| `interviewer/storage.py` | 14 | `WorkspaceStore.__init__`, `_connect`, `_init_db`, `save_interview`, `list_interviews`, `delete_interview`, `get_interview`, `_row_to_item`, `update_interview`, `count_interviews`, `_filter_conditions`, `search_interviews`, `backup`, `restore` | SQLite persistence for saved interview snapshots. | Save/list/compare tests pass; migration and restart recovery coverage is incomplete. |
| `interviewer/webapp.py` | 10 | `serve`, `Handler.__init__`, `clear_session`, `log_message`, `send_json`, `read_json`, `do_GET`, `do_POST`, `dispatch`, `start_session` | Loopback HTTP adapter for the web workspace and copilot. | Unit tests exercise selected dispatch/service paths, not real HTTP/browser interactions. |
| `interviewer/textutil.py` | 4 | `normalize`, `has_text`, `one_line`, `read_text` | Text handling and file reads. | Covered indirectly; comprehensive malformed-input tests are missing. |
| `interviewer/gitio.py` | 2 | `_env`, `git` | Read-only Git subprocess adapter. | Exercised by cite/facts tests; broad OS and malformed-repository coverage is incomplete. |
| `interviewer/github_public.py` | 3 | `repository_slug`, `_get_json`, `public_repository_facts` | Optional public GitHub metadata lookup. | No current automated integration test; network access is optional and not used by the offline harness. |
| `interviewer/main.py` | 1 | `main` | JSON-lines command protocol; one JSON response per input line, logs to stderr. | Empty rank request was checked manually; complete malformed-input/EOF protocol suite is missing. |
| `interviewer/heuristics.py` | 0 | Constants only | Declares the deterministic thresholds and ranking weights. | Values are exposed in reports; persona calibration is incomplete. |
| `entry.py` | 0 | Import-only shim | Class-mode harness entry point. | Candidate 01 class-mode run passed. |

## Tests and tools

| File | Definitions | Test functions | Scope |
| --- | ---: | ---: | --- |
| `tests/test_baseline.py` | 13 | 12 | Brief, question anchors, answer grounding, report, determinism, ranking order. |
| `tests/test_cite.py` | 18 | 15 | Text, answer, code, path, and commit citations. |
| `tests/test_claims.py` | 4 | 4 | Claim status and fuzzy source matching. |
| `tests/test_facts.py` | 16 | 13 | Git facts and selected provenance signals. |
| `tests/test_resume_jd.py` | 5 | 5 | Resume project parsing and requirement extraction. |
| `tests/test_webapp.py` | 6 | 5 | Selected adapter and storage behavior. |
| `tests/helpers.py` | 3 | 0 | Synthetic repositories and command helpers. |
| `tools/demo.py` | 3 | 0 | Demo fixture creation. |
| `tools/facts_report.py` | 1 | 0 | Facts inspection utility. |

The inventory intentionally leaves the user-only `RESEARCH.md` and `SOLUTION.md` untouched.