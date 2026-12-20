"""Every threshold the system uses lives here, with where it came from.

The report must declare each heuristic: raw value, threshold, verdict, source. Keeping them in one
file lets the report print this table automatically. Replace the sources marked [calibrate] with
your own numbers from your synthetic candidates before you submit.
"""

BULK_COMMIT_SHARE = 0.8      # share of all added lines that arrived in one commit
BULK_MAX_COMMITS = 3         # ... in a history with at most this many commits
PERIOD_GRACE_MONTHS = 1      # commits this many months after the resume period count as late

SOURCES = {
    "bulk_commit_share": "[calibrate: compute on all repositories you have; genuine ones should be far below]",
    "period_grace_months": "[calibrate: choose from your synthetic candidates]",
}
