"""Seven deterministic, evidence-backed methods for the IICPC harness."""
import sys

from . import heuristics as H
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
        self._asked = {}
        self._feedback = {}
        self._last_suggested = None
        self._repo_attribution = {}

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
                if result["status"] == "provided output":
                    text = "The interviewer supplied build or run output for review; project code was not executed."
                else:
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
                "relevance": self._relevance(project),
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
            self._repo_attribution[repo] = {"matched": matched, "basis": basis, "facts": facts}
            prov = provenance(path, self.cite, repo, identity)
            return facts_statements(repo, facts, prov, matched, share, basis, period, self.cite)
        except Exception as exc:  # keep going; the interviewer still gets a brief
            print("facts failed for %s: %s: %s" % (repo, type(exc).__name__, exc), file=sys.stderr)
            return []

    def _relevance(self, project):
        """Explain job overlap without treating project names as proof of skill."""
        project_terms = set(t.lower() for t in project.get("name", "").split() if len(t) > 2)
        matches = sum(1 for req in self.requirements if project_terms & set(t.lower() for t in req["text"].split()))
        return "Project name overlaps with %d job requirement(s); ask about the actual work to assess fit." % matches

    def _make_questions(self):
        questions = []
        for project in self.projects:
            if project.get("from_repo_only") or not project["name"]:
                continue
            name = project["name"]
            questions.append(("ownership", 2, name,
                              "In %s, which parts did you write yourself, and what was the first thing you built?" % name,
                              "Checks who built what and in which order.", None))
            questions.append(("understanding", 2, name,
                              "Walk me through what happens in %s from the moment it starts to the moment it finishes." % name,
                              "Checks that the candidate can explain how the project works.", None))
        if self.projects and self.projects[0]["name"]:
            name = self.projects[0]["name"]
            questions.append(("design_reasoning", 3, name,
                              "What is one decision in %s that you would make differently now, and why?" % name,
                              "Checks the reasoning behind a trade-off.", None))
        for requirement in self.requirements:
            if requirement["kind"] == "must":
                questions.append(("job_fit", 2, None,
                                  "The job asks for this: %s Where in your projects did you use it?" % one_line(requirement["text"]),
                                  "Checks a must-have requirement of the job.", requirement["text"]))
        return questions[:MAX_QUESTIONS]

    # ---------------------------------------------------------------- suggest
    def suggest(self):
        if self.turn >= MAX_QUESTIONS or self.turn >= len(self._questions):
            return {"question": None, "reason": "No more useful questions are planned, or the limit of %d is reached." % MAX_QUESTIONS}
        area, level, project, question, reason, requirement = self._questions[self.turn]
        self._last_suggested = {"area": area, "level": level, "project": project, "requirement": requirement}
        reply = {"question": one_line(question), "reason": one_line(reason), "area": area}
        if project:
            reply["project"] = project
        return reply

    # ------------------------------------------------------------------ asked
    def asked(self, question):
        meta = dict(self._last_suggested or {"area": "understanding", "level": 1, "project": None, "requirement": None})
        meta["question"] = one_line(question)
        self._asked[self.turn + 1] = meta
        self.turn += 1
        return {}

    # ----------------------------------------------------------------- record
    def record(self, candidate_answer):
        text = candidate_answer if isinstance(candidate_answer, str) else ""
        self._answers[self.turn] = text
        self.cite.add_answer(self.turn, text)
        level = self._answer_level(text)
        quote = " ".join(text.split())[:160]
        evidence = keep(self.cite.answer(self.turn, quote)) if quote else []
        meta = self._asked.get(self.turn, {})
        self._feedback[self.turn] = {"area": meta.get("area", "understanding"),
                                     "project": meta.get("project"),
                                     "requirement": meta.get("requirement"),
                                     "level": level, "evidence": evidence}
        if level is None:
            assessment = "There is not enough detail in this answer to assess the asked question."
            follow_up = "Could you give one concrete example from the project?"
        else:
            assessment = "The answer shows level %d evidence for the asked question. Review the cited answer before deciding." % level
            follow_up = None
        result = {"assessment": assessment, "follow_up": follow_up}
        if evidence:
            result["evidence"] = evidence
        return result

    @staticmethod
    def _answer_level(text):
        """Small transparent rubric: what (1), how (2), why/trade-offs (3), adapt (4)."""
        words = [w.lower().strip(".,!?;:()[]{}\"'") for w in text.split()]
        if len(words) < H.ANSWER_MIN_WORDS or any(phrase in " ".join(words) for phrase in ("i don't know", "not sure")):
            return None
        level = 1
        if len(set(words) & H.ANSWER_MECHANISM_MARKERS) >= 1:
            level = 2
        if len(set(words) & H.ANSWER_REASON_MARKERS) >= 1:
            level = 3
        if level >= 3 and len(set(words) & H.ANSWER_ADAPT_MARKERS) >= 1:
            level = 4
        return level

    # ------------------------------------------------------------------ notes
    def notes(self):
        verified, unclear = [], []
        # Claim checks are already shown in the evidence brief. Notes are for
        # interview answers, so a zero-turn session must not imply an answer
        # was evaluated.
        for turn, item in sorted(self._feedback.items()):
            if item["level"] is not None and item["evidence"]:
                verified.append({"text": "Turn %d has provisional level %d evidence for %s." %
                                       (turn, item["level"], item["area"]), "evidence": item["evidence"]})
        return {"verified": verified[:NOTE_LIMIT], "contradicted": [], "unclear": unclear[:NOTE_LIMIT]}

    # ----------------------------------------------------------------- report
    def report(self):
        projects = []
        for project in self.projects:
            claim_checks = [check_claim(project.get("repo"), b, self.cite)
                            for b in project["bullets"] if project.get("repo")]
            ownership = [f for f in self._feedback.values()
                         if f["area"] == "ownership" and f["project"] == project.get("name")
                         and f["level"] is not None and f["evidence"]]
            attribution = self._repo_attribution.get(project.get("repo"), {})
            direct_match = bool(attribution.get("matched")) and attribution.get("basis") == "name or link handle"
            verified_claims = bool(claim_checks) and all(s == "verified" for s, _e in claim_checks)
            verdict = "Author" if direct_match and ownership and (verified_claims or not project["bullets"]) else "Inconclusive"
            evidence = [e for _status, ev in claim_checks for e in ev]
            evidence.extend(e for turn in ownership for e in turn["evidence"])
            if direct_match:
                facts = attribution.get("facts", {})
                author = next((a for a in facts.get("authors", []) if a["name"] in attribution.get("matched", [])), None)
                if author:
                    evidence.extend(keep(self.cite.commit(project.get("repo"), author["latest_commit"])))
            projects.append({
                "name": project["name"] or "(unnamed project)",
                "repo": project.get("repo"),
                "verdict": verdict,
                "evidence": evidence or (keep(self.cite.resume(project["title"])) if not project.get("from_repo_only") else []),
            })
        job_fit = []
        for requirement in self.requirements:
            answers = [f for f in self._feedback.values() if f["area"] == "job_fit"
                       and f["requirement"] == requirement["text"] and f["level"] is not None and f["evidence"]]
            level = max((f["level"] for f in answers), default=None)
            job_fit.append({"requirement": one_line(requirement["text"]), "level": level,
                            "evidence": [e for f in answers for e in f["evidence"]] or keep(self.cite.job_description(requirement["text"]))})
        answered_projects = [p for p in projects if p["repo"] and not p.get("from_repo_only")]
        authored = [p for p in answered_projects if p["verdict"] == "Author"]
        overall = "Author" if answered_projects and len(authored) == len(answered_projects) else "Inconclusive"
        skills = {}
        for area in ("ownership", "understanding", "design_reasoning"):
            values = [f for f in self._feedback.values() if f["area"] == area and f["level"] is not None and f["evidence"]]
            skills[area] = {"level": max((f["level"] for f in values), default=None),
                            "evidence": [e for f in values for e in f["evidence"]]}
        heuristics = [
            {"name": "Answer detail rubric", "raw_value": "word and marker presence",
             "threshold": "%d+ words; mechanism, reasoning, then adaptation markers" % H.ANSWER_MIN_WORDS,
             "verdict": "provisional signal only; not semantic assessment", "source": "interviewer/heuristics.py"},
            {"name": "Claim text overlap", "raw_value": "distinct meaningful words on one tracked text line",
             "threshold": "%d or more overlapping words" % H.CLAIM_MIN_OVERLAP,
             "verdict": "text match for review; absence is unverified, never contradiction", "source": "interviewer/heuristics.py"},
            {"name": "Bulk commit concentration", "raw_value": "share of surviving additions from the largest commit",
             "threshold": "at least %.0f%% and no more than %d total commits" % (100 * H.BULK_COMMIT_SHARE, H.BULK_MAX_COMMITS),
             "verdict": "repository-history context only; not an authorship finding", "source": "interviewer/heuristics.py"},
            {"name": "Resume-period timing", "raw_value": "commit date after the resume project period",
             "threshold": "more than %d month(s) after the listed end month" % H.PERIOD_GRACE_MONTHS,
             "verdict": "date context only; dates and resume periods can be incomplete", "source": "interviewer/heuristics.py"},
            {"name": "Harness ranking points", "raw_value": "supported report fields only",
             "threshold": "%d overall + %d per project + %d × skill level + %d × job-fit level" %
                         (H.RANK_POINTS_OVERALL, H.RANK_POINTS_PROJECT, H.RANK_POINTS_SKILL, H.RANK_POINTS_JOB_FIT),
             "verdict": "visible ordering aid, not a calibrated hiring score", "source": "interviewer/heuristics.py"},
        ]
        return {
            "verdict": overall,
            "evidence": [e for p in authored for e in p["evidence"]],
            "summary": ("Recorded %d answer(s). The deterministic rubric provides provisional skill signals; project authorship stays inconclusive unless repository identity, claim evidence, and an ownership answer agree." % len(self._answers)),
            "projects": projects,
            "skills": skills,
            "job_fit": job_fit,
            "heuristics": heuristics,
        }

    # ------------------------------------------------------------------- rank
    def rank(self, job_description, reports):
        rows = []
        for item in reports:
            candidate = str(item.get("candidate", ""))
            report = item.get("report") if isinstance(item.get("report"), dict) else {}
            points = 0
            if report.get("verdict") == "Author" and report.get("evidence"):
                points += H.RANK_POINTS_OVERALL
            for project in report.get("projects", []):
                if isinstance(project, dict) and project.get("verdict") == "Author" and project.get("evidence"):
                    points += H.RANK_POINTS_PROJECT
            for area in (report.get("skills", {}) or {}).values():
                if isinstance(area, dict) and area.get("level") and area.get("evidence"):
                    points += H.RANK_POINTS_SKILL * int(area["level"])
            for fit in report.get("job_fit", []):
                if isinstance(fit, dict) and fit.get("level") and fit.get("evidence"):
                    points += H.RANK_POINTS_JOB_FIT * int(fit["level"])
            rows.append((candidate, points))
        rows.sort(key=lambda pair: (-pair[1], pair[0]))
        return {"ranking": [{"candidate": candidate,
                             "reason": "Evidence-backed score %d; candidate id breaks ties." % points}
                            for candidate, points in rows]}

