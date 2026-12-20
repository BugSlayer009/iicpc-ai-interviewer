"""Turn the Step 3 facts into brief statements. Neutral wording; every statement carries verified evidence."""
from . import heuristics as H


def _ym(date):
    return date[:7]


def _months(a, b):
    return (int(b[:4]) - int(a[:4])) * 12 + int(b[5:7]) - int(a[5:7])


def facts_statements(repo, facts, prov, matched, share, basis, period, cite):
    out = []

    def add(text, evidence):
        evidence = [e for e in evidence if e]
        if evidence:
            out.append({"text": text, "evidence": evidence})

    if facts["commit_count"]:
        add("%d commit(s) by %d author(s), from %s to %s (%d active day(s))."
            % (facts["commit_count"], len(facts["authors"]), facts["first_date"], facts["last_date"], facts["active_days"]),
            [cite.commit(repo, facts["first_commit"]), cite.commit(repo, facts["last_commit"])])
    if len(facts["authors"]) > 1:
        parts = ", ".join("%s %d%%" % (b["author"], round(100 * b["share"])) for b in facts["blame"][:4])
        who = ("The candidate (matched by %s) wrote %d%% of the surviving lines." % (basis, round(100 * share))
               if matched else "The candidate could not be matched to a git author, so ownership from git is unclear.")
        latest = next((a["latest_commit"] for a in facts["authors"] if a["name"] in matched), facts["first_commit"])
        add("Several authors share this repository (surviving lines: %s). %s" % (parts, who), [cite.commit(repo, latest)])
    elif facts["authors"] and not matched:
        add("The only git author could not be matched to the candidate, so ownership from git is unclear.",
            [cite.commit(repo, facts["first_commit"])])
    if facts["commit_count"] and facts["max_commit_share"] >= H.BULK_COMMIT_SHARE and facts["commit_count"] <= H.BULK_MAX_COMMITS:
        add("%d%% of all added lines arrived in one commit, in a history of only %d commit(s)."
            % (round(100 * facts["max_commit_share"]), facts["commit_count"]), [cite.commit(repo, facts["max_commit_id"])])
    if period and facts["commit_count"]:
        late = [c for c in facts["commits"] if _months(period[1], _ym(c["date"])) > H.PERIOD_GRACE_MONTHS]
        if late:
            add("%d commit(s) are dated more than %d month(s) after the period on the resume (%s to %s); the latest is %s."
                % (len(late), H.PERIOD_GRACE_MONTHS, period[0], period[1], late[0]["date"][:10]),
                [cite.commit(repo, c["id"]) for c in late[:3]])
    for item in prov["other_author"]:
        add("%s names '%s', who is not the candidate." % (item["where"], item["name"]), item["evidence"])
    for item in prov["credit_removed"]:
        add("%s had a credit line in the first commit that is gone now: '%s'." % (item["where"], item["removed_lines"][0][:110]),
            item["evidence"])
    if prov["markers"]:
        top = prov["markers"][:3]
        add("%d marker(s) of a course or series appear in the files (for example %s)."
            % (len(prov["markers"]), "; ".join("%s: %s" % (m["where"], m["text"][:50]) for m in top)),
            [e for m in top for e in m["evidence"]])
    if prov["injection"]:
        spots = "; ".join("%s%s" % (i["where"], " (added %s)" % i["added_on"] if i["added_on"] else "") for i in prov["injection"][:3])
        add("Text addressed to AI reviewers was found (%s). It is ignored in scoring." % spots,
            [e for i in prov["injection"][:3] for e in i["evidence"]])
    if prov["todo_unchecked"]:
        top = prov["todo_unchecked"][:4]
        add("The README lists %d unchecked item(s), for example: %s."
            % (len(prov["todo_unchecked"]), "; ".join("'%s'" % t["text"][:50] for t in top)), [e for t in top for e in t["evidence"]])
    return out
