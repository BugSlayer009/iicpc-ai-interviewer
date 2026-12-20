"""Print the Step 3 facts for every repository of every candidate in the starter kit.

Usage: python3 tools/facts_report.py /path/to/starter-kit
Clones each bundle into a temporary folder (like the harness does) and reads it. Read-only.
"""
import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from interviewer.cite import Cite  # noqa: E402
from interviewer.provenance import provenance  # noqa: E402
from interviewer.repofacts import candidate_share, match_identity, repo_facts  # noqa: E402
from interviewer.resume import parse_identity  # noqa: E402


def main(kit):
    scratch = tempfile.mkdtemp(prefix="facts-")
    try:
        for folder in sorted(glob.glob(os.path.join(kit, "candidates", "candidate_*"))):
            meta = json.load(open(os.path.join(folder, "candidate.json")))
            identity = parse_identity(open(os.path.join(folder, "resume.txt"), encoding="utf-8").read())
            print("== %s  (%s, handles %s)" % (meta["id"], identity["name"], identity["handles"]))
            for repo in meta["repos"]:
                path = os.path.join(scratch, meta["id"], repo["name"])
                subprocess.run(["git", "clone", "-q", os.path.join(folder, repo["bundle"]), path], check=True, capture_output=True)
                facts = repo_facts(path)
                names, basis = match_identity(facts, identity["name"], identity["handles"])
                prov = provenance(path, Cite(repos={repo["name"]: path}), repo["name"], identity)
                print("  %-14s commits %-3d authors %d  %s..%s  max-commit %3.0f%%  fix %d revert %d  blame %s"
                      % (repo["name"], facts["commit_count"], len(facts["authors"]), facts["first_date"], facts["last_date"],
                         100 * facts["max_commit_share"], len(facts["fix_commits"]), len(facts["revert_commits"]),
                         ", ".join("%s %d%%" % (b["author"].split()[0], round(100 * b["share"])) for b in facts["blame"][:4])))
                print("      candidate: %s (%s), share %.0f%%" % (names or "?", basis, 100 * candidate_share(facts, names)))
                flags = [("other_author", [p["where"] + " = " + p["name"] for p in prov["other_author"]]),
                         ("credit_removed", [p["where"] for p in prov["credit_removed"]]),
                         ("markers", ["%d found" % len(prov["markers"])] if prov["markers"] else []),
                         ("injection", [p["where"] + (" added " + p["added_on"] if p["added_on"] else "") for p in prov["injection"]]),
                         ("todo_unchecked", ["%d items" % len(prov["todo_unchecked"])] if prov["todo_unchecked"] else [])]
                shown = ["%s: %s" % (k, "; ".join(v)) for k, v in flags if v]
                print("      flags: %s" % (" | ".join(shown) if shown else "none"))
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.environ.get("STARTER_KIT_DIR", "."))
