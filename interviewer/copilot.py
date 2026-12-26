"""Seven deterministic, evidence-backed methods for the IICPC harness."""
import sys

from . import heuristics as H
from .cite import Cite, keep
from .buildlog import diagnose
from .claims import check_answer, check_claim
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
        self._claim_anchors = {}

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
        brief_projects = []
        for project in self.projects:
            repo = project.get("repo")
            result = status.get(repo) if repo else None
            claims = []
            verified_anchors = []
            for bullet in project["bullets"]:
                claim_status, claim_ev = check_claim(repo, bullet, self.cite) if repo and repo in repo_paths else ("unverifiable", [])
                claims.append({"claim": one_line(bullet) or "(empty)", "status": claim_status,
                               "evidence": claim_ev or keep(self.cite.resume(bullet))})
                if claim_status == "verified" and claim_ev:
                    verified_anchors.append((bullet, claim_ev))
            self._claim_anchors[project.get("name")] = verified_anchors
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
        # Question anchors are built only after repository facts and verified
        # claim citations have been collected.
        self._questions = self._make_questions()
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
        ownership = []
        understanding = []
        design = []
        for project in self.projects:
            repo = project.get("repo")
            if not repo:
                continue
            name = project.get("name") or repo
            claim_anchor = next(iter(self._claim_anchors.get(project.get("name"), [])), None)
            facts = self._repo_attribution.get(repo, {}).get("facts", {})
            commits = facts.get("commits", [])
            anchor_commit = next((c for c in commits if "revert" in c.get("subject", "").lower()), None)
            anchor_commit = anchor_commit or next((c for c in commits if any(
                marker in c.get("subject", "").lower().split()
                for marker in ("fix", "fixed", "bug", "repair", "correct"))), None)
            anchor_commit = anchor_commit or (commits[0] if commits else None)
            if claim_anchor:
                claim, code_evidence = claim_anchor
                quoted = one_line(claim)[:180]
                anchor_evidence = keep(self.cite.resume(claim), *code_evidence)
                ownership.append(("ownership", 2, name,
                                  "Your resume says '%s'. Which part did you implement first, and how did you test it?" % quoted,
                                  "Connects a resume claim to its tracked implementation and a check the candidate performed.",
                                  None, anchor_evidence))
                understanding.append(("understanding", 2, name,
                                      "For the '%s' feature in %s, trace one input through the code to its result." % (quoted, name),
                                      "Checks the real code path behind a matched project claim.", None, anchor_evidence))
            elif anchor_commit:
                sha = anchor_commit.get("id", "")
                subject = one_line(anchor_commit.get("subject", "repository change"))[:120]
                anchor_evidence = keep(self.cite.commit(repo, sha))
                ownership.append(("ownership", 2, name,
                                  "Commit %s says '%s'. What was wrong before this change, and how did you verify the fix?" % (sha[:7], subject),
                                  "Uses a real history event to ask about the candidate's process.", None, anchor_evidence))
                understanding.append(("understanding", 2, name,
                                      "Commit %s changed %s. Which code path did it affect, and what behavior changed?" % (sha[:7], subject),
                                      "Checks a code path tied to a verified repository commit.", None, anchor_evidence))
            if anchor_commit:
                sha = anchor_commit.get("id", "")
                subject = one_line(anchor_commit.get("subject", "repository change"))[:120]
                design.append(("design_reasoning", 3, name,
                               "Commit %s changed '%s'. What alternative did you consider, and what trade-off did the change make?" % (sha[:7], subject),
                               "Asks for the decision process behind a real repository change.", None,
                               keep(self.cite.commit(repo, sha))))
        for requirement in self.requirements:
            if requirement["kind"] == "must":
                job_evidence = keep(self.cite.job_description(requirement["text"]))
                questions = (("job_fit", 2, None,
                              "The job requires '%s'. Where did you apply it, and what did you verify?" % one_line(requirement["text"]),
                              "Checks a concrete must-have requirement from the supplied job description.", requirement["text"], job_evidence),)
                understanding.extend(questions)
        # Put one ownership question per repository first. This preserves minimum
        # project coverage before spending the remaining question budget on depth.
        questions = ownership + understanding + design
        return questions[:MAX_QUESTIONS]

    # ---------------------------------------------------------------- suggest
    def suggest(self):
        if self.turn >= MAX_QUESTIONS or self.turn >= len(self._questions):
            return {"question": None, "reason": "No more useful questions are planned, or the limit of %d is reached." % MAX_QUESTIONS}
        area, level, project, question, reason, requirement, evidence = self._questions[self.turn]
        self._last_suggested = {"area": area, "level": level, "project": project,
                                "requirement": requirement, "evidence": evidence,
                                "question": one_line(question)}
        reply = {"question": one_line(question), "reason": one_line(reason), "area": area}
        if project:
            reply["project"] = project
        if evidence:
            reply["evidence"] = evidence
        return reply

    # ------------------------------------------------------------------ asked
    def asked(self, question):
        meta = dict(self._last_suggested or {"area": "understanding", "level": 1, "project": None, "requirement": None})
        meta["question"] = one_line(question)
        suggested = one_line((self._last_suggested or {}).get("question", "")).lower()
        actual = meta["question"].lower()
        if actual != suggested:
            meta["project"] = None
            meta["requirement"] = None
            for project in self.projects:
                if any(token and token in actual for token in (project.get("name", "").lower(), project.get("repo", "").lower())):
                    meta["project"] = project.get("name")
                    break
            if any(term in actual for term in ("job requires", "must-have", "role requires", "job description")):
                meta["area"] = "job_fit"
                match = next((r["text"] for r in self.requirements if one_line(r["text"]).lower() in actual), None)
                meta["requirement"] = match
            elif any(term in actual for term in ("why", "alternative", "trade-off", "tradeoff", "cost of", "decision")):
                meta["area"] = "design_reasoning"
            elif any(term in actual for term in ("who wrote", "which part", "your contribution", "what did you build", "what did you implement")):
                meta["area"] = "ownership"
            else:
                meta["area"] = "understanding"
            # A changed/custom question cannot inherit an anchor unless it
            # retains a concrete project or requirement link.
            if not meta.get("project") and not meta.get("requirement"):
                meta["evidence"] = []
        self._asked[self.turn + 1] = meta
        self.turn += 1
        return {}

    # ----------------------------------------------------------------- record
    def record(self, candidate_answer):
        text = candidate_answer if isinstance(candidate_answer, str) else ""
        # Answers are untrusted input. Bound storage and drop control characters before
        # citations or deterministic heuristics inspect them.
        text = "".join(ch for ch in text[:10000] if ch in "\n\t" or ord(ch) >= 32)
        self._answers[self.turn] = text
        self.cite.add_answer(self.turn, text)
        meta = self._asked.get(self.turn, {})
        repository_evidence = self._answer_repository_evidence(text, meta)
        # An answer's length or generic rubric words are not evidence of skill. A
        # provisional level is only emitted when its factual content matches a real
        # line in the selected repository.
        level = self._answer_level(text) if repository_evidence else None
        asked_level = meta.get("level")
        if level is not None and isinstance(asked_level, int):
            level = min(level, asked_level)
        quote = " ".join(text.split())[:160]
        answer_evidence = keep(self.cite.answer(self.turn, quote)) if quote else []
        evidence = repository_evidence + answer_evidence
        self._feedback[self.turn] = {"area": meta.get("area", "understanding"),
                                     "project": meta.get("project"),
                                     "requirement": meta.get("requirement"),
                                     "level": level, "evidence": evidence}
        if not text.strip():
            assessment = "No-answer: the response is empty, so no skill level was assigned."
            follow_up = "Would you like to add an answer or pass on this question?"
        elif not repository_evidence:
            assessment = "Unclear: no matching repository evidence was found, so no skill level was assigned."
            follow_up = "Could you give one concrete example from the project?"
        elif level is None:
            assessment = "Weak: repository-related detail was found, but there is not enough detail to assess the asked question."
            follow_up = "Could you explain one concrete step or decision from the project?"
        else:
            assessment = "Partial: the answer includes repository-grounded detail at level %d. Review the cited source and answer before deciding." % level
            follow_up = None
        result = {"assessment": assessment, "follow_up": follow_up}
        if evidence:
            result["evidence"] = evidence
        return result

    def _answer_repository_evidence(self, text, meta):
        """Return real source citations whose tracked text overlaps the answer."""
        project_name = meta.get("project")
        projects = [p for p in self.projects if p.get("name") == project_name and p.get("repo")]
        if not projects and meta.get("requirement"):
            projects = [p for p in self.projects if p.get("repo")]
        evidence = []
        for project in projects:
            evidence.extend(check_answer(project["repo"], text, self.cite))
        # Keep citation order stable and remove duplicate line references.
        unique = []
        seen = set()
        for item in evidence:
            key = (item.get("repo"), item.get("path"), item.get("start_line"), item.get("end_line"))
            if key not in seen:
                seen.add(key)
                unique.append(item)
        return unique[:3]

    @staticmethod
    def _answer_level(text):
        """Small transparent rubric: what (1), how (2), why/trade-offs (3), adapt (4)."""
        words = [w.lower().strip(".,!?;:()[]{}\"'") for w in text.split()]
        if not words or any(phrase in " ".join(words) for phrase in ("i don't know", "not sure")):
            return None
        level = 1
        has_mechanism = bool(set(words) & H.ANSWER_MECHANISM_MARKERS)
        has_reasoning = bool(set(words) & H.ANSWER_REASON_MARKERS)
        if has_mechanism:
            level = 2
        if has_mechanism and has_reasoning:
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
            repository_evidence = [e for e in item["evidence"] if e.get("type") in ("code", "commit", "build")]
            if item["level"] is not None and repository_evidence:
                verified.append({"text": "Turn %d has provisional level %d evidence for %s." %
                                       (turn, item["level"], item["area"]), "evidence": item["evidence"]})
            elif item["evidence"]:
                unclear.append({"text": "Turn %d is not assessed because the answer did not match repository evidence." % turn,
                                "evidence": item["evidence"]})
        return {"verified": verified[:NOTE_LIMIT], "contradicted": [], "unclear": unclear[:NOTE_LIMIT]}

    # ----------------------------------------------------------------- report
    def report(self):
        projects = []
        for project in self.projects:
            claim_checks = [check_claim(project.get("repo"), b, self.cite)
                            for b in project["bullets"] if project.get("repo")]
            ownership = [f for f in self._feedback.values()
                         if f["area"] == "ownership" and f["project"] == project.get("name")
                         and isinstance(f["level"], int) and f["level"] >= 2 and f["evidence"]]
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
            {"name": "Answer source overlap", "raw_value": "distinct answer terms matching one tracked source line",
             "threshold": "%d distinct meaningful terms; character 3-gram similarity at least %.2f for spelling variants; levels capped at the asked question level" %
                         (H.ANSWER_MIN_MATCHES, H.ANSWER_TRIGRAM_THRESHOLD),
             "verdict": "repository-grounding gate; marker-based levels remain provisional and do not detect contradictions", "source": "interviewer/claims.py and interviewer/heuristics.py"},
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
        rows = {}
        for item in reports:
            candidate = str(item.get("candidate", ""))
            report = item.get("report") if isinstance(item.get("report"), dict) else {}
            if not candidate:
                continue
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
            verdict = report.get("verdict") if report.get("verdict") in ("Author", "Not Author") else "Inconclusive"
            order = {"Author": 0, "Inconclusive": 1, "Not Author": 2}[verdict]
            # Resolve duplicate IDs deterministically instead of depending on input order.
            previous = rows.get(candidate)
            value = (order, points, verdict)
            if previous is None or value < previous:
                rows[candidate] = value
        ordered = sorted(rows.items(), key=lambda pair: (pair[1][0], -pair[1][1], pair[0]))
        return {"ranking": [{"candidate": candidate,
                             "reason": "%s; evidence-backed score %d; stable candidate-id tie-break." % (value[2], value[1])}
                            for candidate, value in ordered]}

