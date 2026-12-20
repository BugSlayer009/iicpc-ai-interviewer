"""Run a self-contained, fictional interview through the IICPC copilot."""
import json
import os
import subprocess
import tempfile

from interviewer.copilot import Copilot


def write(path, text):
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


def git(repo, *args):
    subprocess.run(["git", "-C", repo] + list(args), check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main():
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with tempfile.TemporaryDirectory(prefix=".iicpc-demo-", dir=project_root) as folder:
        repo = os.path.join(folder, "task-api")
        os.makedirs(repo)
        git(repo, "init", "-q", "-b", "main")
        git(repo, "config", "user.name", "Avery Example")
        git(repo, "config", "user.email", "avery@example.invalid")
        write(os.path.join(repo, "app.py"),
              '"""Tiny fictional task API example."""\n\n'
              'def create_task(title, store):\n'
              '    """Save a task and return its identifier."""\n'
              '    task_id = store.insert({"title": title})\n'
              '    return task_id\n')
        git(repo, "add", "app.py")
        git(repo, "commit", "-q", "-m", "Add task creation endpoint")

        resume_path = os.path.join(folder, "resume.txt")
        job_path = os.path.join(folder, "job.md")
        build_path = os.path.join(folder, "build.log")
        write(resume_path,
              "Avery Example\n\nPROJECTS\nTask API\n"
              "https://github.com/example/task-api\n"
              "- The task creation function stores a task and returns its identifier.\n")
        write(job_path,
              "# Software Intern\n\nMust have:\n"
              "- Python programming and automated tests.\n")
        write(build_path, "Build completed successfully.\n")

        inputs = {
            "resume": {"text_path": resume_path},
            "repos": [{"name": "task-api", "url": "https://github.com/example/task-api", "path": repo}],
            "job_description": {"path": job_path},
            "build_results": [{"repo": "task-api", "status": "success",
                               "build_command": "python -m unittest", "build_log_path": build_path}],
            "mode": "copilot",
        }

        copilot = Copilot()
        brief = copilot.start(**inputs)
        print("1. START — evidence brief")
        print(json.dumps({"summary": brief["summary"], "projects": brief["projects"]}, indent=2))

        answer = ("I wrote the task function first. It stores the title, then returns the new identifier. "
                  "I chose that sequence because callers need the stored task id.")
        print("\n2. SUGGEST → ASKED → RECORD — one interview turn")
        question = copilot.suggest()
        print("Suggested:", question["question"])
        copilot.asked(question["question"])
        print("Answer:", answer)
        print("Feedback:", json.dumps(copilot.record(answer), indent=2))

        print("\n3. NOTES — reviewable observations")
        print(json.dumps(copilot.notes(), indent=2))

        report = copilot.report()
        print("\n4. REPORT — structured interview outcome")
        print(json.dumps(report, indent=2))

        print("\n5. RANK — compare reports from completed interviews")
        print(json.dumps(copilot.rank(inputs["job_description"], [
            {"candidate": "demo-candidate", "report": report}
        ]), indent=2))


if __name__ == "__main__":
    main()

