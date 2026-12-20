"""The seven harness methods.

THIS IS A BASELINE (Steps 0 and 1 of the guide). It always returns valid replies
with verified evidence, but it does not judge anything yet:
claims stay 'unverifiable', answers are only recorded, the verdict is Inconclusive,
and every level is null. Steps 3-13 replace those parts one at a time.
"""
import sys

from .cite import Cite, keep
from .buildlog import diagnose
from .claims import check_claim
from .brief_facts import facts_statements
from .jd import parse_requirements
from .provenance import provenance
from .repofacts import candidate_share, match_identity, repo_facts
from .resume import match_repos, parse_identity, parse_projects
from .textutil import one_line, read_text

MAX_QUESTIONS = 10
NOTE_LIMIT = 12


class Copilot(object):
    def __init__(self):
        self._reset()

    def _reset(self):
        self.mode = "copilot"
        self.cite = Cite()
        self.projects = []
        self.requirements = []
        self.turn = 0
        self._questions = []
        self._answers = {}

    # ------------------------------------------------------------------ start
    def start(self, resume, repos, job_description, build_results, mode):
        self._reset()
        self.mode = mode
        self.cite = Cite.from_start(resume, repos, job_description, build_results)
        resume_text = read_text(resume.get("text_path"))
        jd_text = read_text(job_description.get("path"))
        self.projects = parse_projects(resume_text)
        identity = parse_identity(resume_text)
        repo_paths = dict((r["name"], r["path"]) for r in repos or [])
        unmatched = match_repos(self.projects, repos)
        for name in unmatched:  # a repository that no resume project points to still gets verified
            self.projects.append({"title": name, "name": name, "url": None, "bullets": [], "repo": name,
                                  "from_repo_only": True})
        self.requirements = parse_requirements(jd_text)
        status = dict((r["repo"], r) for r in build_results or [])
        self._questions = self._make_questions()

        brief_projects = []
        for project in self.projects:
            repo = project.get("repo")
            result = status.get(repo) if repo else None
            claims = []
            for bullet in project["bullets"]:
                claim_status, claim_ev = check_claim(repo, bullet, self.cite) if repo and repo in repo_paths else ("unverifiable", [])
                claims.append({"claim": one_line(bullet) or "(empty)", "status": claim_status,
                               "evidence": claim_ev or keep(self.cite.resume(bullet))})
            statements = []
            if repo and repo in repo_paths:
                statements.extend(self._fact_statements(repo, repo_paths[repo], identity, project.get("period")))
            if result is not None:
                diagnosis = diagnose(repo, result, self.cite)
                details = "; ".join(diagnosis["diagnostics"])
                text = "The build ended with status %s (command: %s)." % (result["status"], one_line(result["build_command"]))
                if details:
                    text += " Relevant output: " + details
                if diagnosis["evidence"]:
                    statements.append({"text": text, "evidence": diagnosis["evidence"]})
            if project.get("from_repo_only"):
                overview = "A repository that no project on the resume points to."
            elif repo:
                overview = "Resume project matched to its repository; %d claim(s) listed." % len(project["bullets"])
            else:
                overview = "Resume project with no matching repository, so nothing can be verified from code."
            brief_projects.append({
                "name": project["name"] or "(unnamed project)",
                "repo": repo,
                "overview": overview,
                "relevance": "Relevance to the job is not assessed yet (baseline).",
                "build_status": result["status"] if result is not None else "unknown",
                "claims": claims,
                "statements": statements,
            })
        first_name = self.projects[0]["name"] if self.projects else "the candidate's projects"
        return {
            "summary": ("Evidence brief. %d project(s) found and %d requirement(s) read from the job description. "
                        "Claims are checked conservatively against tracked text; a missing match is unclear, never proof of a false claim."
                        % (len(self.projects), len(self.requirements))),
            "projects": brief_projects,
            "plan": [
                {"area": "ownership", "focus": "Ask which parts of %s the candidate wrote and in what order." % first_name},
                {"area": "understanding", "focus": "Ask how %s works from start to finish." % first_name},
                {"area": "design_reasoning", "focus": "Ask why one important decision in %s was made." % first_name},
                {"area": "job_fit", "focus": "Ask where the candidate used the must-have requirements of the job."},
            ],
        }

    def _fact_statements(self, repo, path, identity, period):
        """Step 3 facts as statements. A problem with one repository must never stop the whole brief."""
        try:
            facts = repo_facts(path)
            matched, basis = match_identity(facts, identity["name"], identity["handles"])
            share = candidate_share(facts, matched)
            prov = provenance(path, self.cite, repo, identity)
            return facts_statements(repo, facts, prov, matched, share, basis, period, self.cite)
        except Exception as exc:  # keep going; the interviewer still gets a brief
            print("facts failed for %s: %s: %s" % (repo, type(exc).__name__, exc), file=sys.stderr)
            return []

    def _make_questions(self):
        questions = []
        for project in self.projects:
            if project.get("from_repo_only") or not project["name"]:
                continue
            name = project["name"]
            questions.append(("ownership", 2, name,
                              "In %s, which parts did you write yourself, and what was the first thing you built?" % name,
                              "Checks who built what and in which order."))
            questions.append(("understanding", 2, name,
                              "Walk me through what happens in %s from the moment it starts to the moment it finishes." % name,
                              "Checks that the candidate can explain how the project works."))
        if self.projects and self.projects[0]["name"]:
            name = self.projects[0]["name"]
            questions.append(("design_reasoning", 3, name,
                              "What is one decision in %s that you would make differently now, and why?" % name,
                              "Checks the reasoning behind a trade-off."))
        for requirement in self.requirements:
            if requirement["kind"] == "must":
                questions.append(("job_fit", 2, None,
                                  "The job asks for this: %s Where in your projects did you use it?" % one_line(requirement["text"]),
                                  "Checks a must-have requirement of the job."))
                break
        return questions[:MAX_QUESTIONS]

    # ---------------------------------------------------------------- suggest
    def suggest(self):
        if self.turn >= MAX_QUESTIONS or self.turn >= len(self._questions):
            return {"question": None, "reason": "No more useful questions are planned, or the limit of %d is reached." % MAX_QUESTIONS}
        area, _level, project, question, reason = self._questions[self.turn]
        reply = {"question": one_line(question), "reason": one_line(reason), "area": area}
        if project:
            reply["project"] = project
        return reply

    # ------------------------------------------------------------------ asked
    def asked(self, question):
        self.turn += 1
        return {}

    # ----------------------------------------------------------------- record
    def record(self, candidate_answer):
        text = candidate_answer if isinstance(candidate_answer, str) else ""
        self._answers[self.turn] = text
        self.cite.add_answer(self.turn, text)
        return {
            "assessment": "Answer recorded. This baseline does not judge answers yet, so please judge it yourself.",
            "follow_up": None,
        }

    # ------------------------------------------------------------------ notes
    def notes(self):
        unclear = []
        for project in self.projects:
            for bullet in project["bullets"]:
                if len(unclear) >= NOTE_LIMIT:
                    break
                unclear.append({"text": "Not yet checked: %s" % one_line(bullet),
                                "evidence": keep(self.cite.resume(bullet))})
        return {"verified": [], "contradicted": [], "unclear": unclear}

    # ----------------------------------------------------------------- report
    def report(self):
        projects = []
        for project in self.projects:
            projects.append({
                "name": project["name"] or "(unnamed project)",
                "repo": project.get("repo"),
                "verdict": "Inconclusive",
                "evidence": keep(self.cite.resume(project["title"])) if not project.get("from_repo_only") else [],
            })
        job_fit = []
        for requirement in self.requirements:
            job_fit.append({"requirement": one_line(requirement["text"]), "level": None,
                            "evidence": keep(self.cite.job_description(requirement["text"]))})
        return {
            "verdict": "Inconclusive",
            "evidence": [],
            "summary": ("Baseline report. No claim has been checked against the code yet and no answer has been judged, "
                        "so the verdict is Inconclusive and every level is empty. %d answer(s) were recorded." % len(self._answers)),
            "projects": projects,
            "skills": {
                "ownership": {"level": None, "evidence": []},
                "understanding": {"level": None, "evidence": []},
                "design_reasoning": {"level": None, "evidence": []},
            },
            "job_fit": job_fit,
            "heuristics": [],
        }

    # ------------------------------------------------------------------- rank
    def rank(self, job_description, reports):
        ids = sorted(str(item.get("candidate")) for item in reports)
        return {"ranking": [{"candidate": cid,
                             "reason": "Baseline ranking: no evidence-based comparison yet; ordered by candidate id."}
                            for cid in ids]}
