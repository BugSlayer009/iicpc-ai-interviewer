"""Explicit, inspectable heuristics used by the deterministic interviewer.

The values are engineering choices, not empirically calibrated thresholds. Reports disclose the
relevant threshold and its source so reviewers can see what a signal means and where it is weak.
"""

BULK_COMMIT_SHARE = 0.8      # share of all added lines that arrived in one commit
BULK_MAX_COMMITS = 3         # ... in a history with at most this many commits
PERIOD_GRACE_MONTHS = 1      # commits this many months after the resume period count as late
RANK_POINTS_OVERALL = 5
RANK_POINTS_PROJECT = 4
RANK_POINTS_SKILL = 2
RANK_POINTS_JOB_FIT = 3
CLAIM_MIN_OVERLAP = 3        # distinct meaningful words on one tracked line
ANSWER_MIN_MATCHES = 3       # distinct repository terms on one tracked source line
ANSWER_TRIGRAM_THRESHOLD = 0.60  # tolerant spelling match for source terms
ANSWER_MECHANISM_MARKERS = frozenset(("then", "request", "function", "calls", "stores", "reads", "writes", "returns", "database", "api", "event", "flow", "first", "next"))
ANSWER_REASON_MARKERS = frozenset(("because", "trade-off", "tradeoff", "alternative", "instead", "chosen", "cost", "benefit", "why"))
ANSWER_ADAPT_MARKERS = frozenset(("would", "adapt", "extend", "scale", "constraint", "changed", "future"))


