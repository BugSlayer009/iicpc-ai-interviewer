"""Read public GitHub repository context without credentials or candidate code execution."""
import json
import re
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

_REPOSITORY_PATH = re.compile(r"^/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?/?$")
_USER_AGENT = "IICPC-Interview-Room/0.1"


def repository_slug(url):
    """Return owner/name only for an ordinary public github.com repository URL."""
    if not isinstance(url, str):
        return None
    parsed = urlparse(url.strip())
    if parsed.scheme not in ("http", "https") or (parsed.hostname or "").lower() not in ("github.com", "www.github.com"):
        return None
    match = _REPOSITORY_PATH.fullmatch(parsed.path)
    if not match:
        return None
    owner, name = match.groups()
    if owner in ("settings", "topics", "collections", "marketplace") or name in ("issues", "pulls", "actions", "settings"):
        return None
    return owner, name


def _get_json(url):
    request = Request(url, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": _USER_AGENT,
        "X-GitHub-Api-Version": "2026-03-10",
    })
    with urlopen(request, timeout=5) as response:
        if response.status in (202, 204):
            return None
        data = response.read(2 * 1024 * 1024 + 1)
        if len(data) > 2 * 1024 * 1024:
            raise ValueError("GitHub returned more data than expected")
        return json.loads(data.decode("utf-8"))


def public_repository_facts(url, github_login=""):
    """Return date-stamped public repository context, or an explicit unavailable state."""
    slug = repository_slug(url)
    if not slug:
        return {"available": False, "reason": "Enter a repository URL on github.com."}
    owner, name = slug
    repo_url = "https://api.github.com/repos/%s/%s" % (owner, name)
    result = {
        "available": True,
        "repository": "%s/%s" % (owner, name),
        "source_url": "https://github.com/%s/%s" % (owner, name),
        "api_source_url": repo_url,
        "retrieved_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "stars": None,
        "forks": None,
        "watchers": None,
        "open_issues_and_pull_requests": None,
        "language": None,
        "default_branch": None,
        "created_at": None,
        "last_push_at": None,
        "is_fork": None,
        "is_archived": None,
        "contributor_stats": "unavailable",
        "total_contributor_commits": None,
        "candidate_login": github_login.strip().lstrip("@").lower() or None,
        "candidate_login_commits": None,
        "candidate_login_status": "not supplied" if not github_login.strip() else "not found in contributor data",
    }
    try:
        repository = _get_json(repo_url)
    except HTTPError as exc:
        result.update(available=False, reason="GitHub repository lookup returned HTTP %d." % exc.code)
        return result
    except (URLError, OSError, ValueError, json.JSONDecodeError) as exc:
        result.update(available=False, reason="Could not read public GitHub data (%s)." % type(exc).__name__)
        return result

    result.update({
        "stars": repository.get("stargazers_count"),
        "forks": repository.get("forks_count"),
        "watchers": repository.get("subscribers_count"),
        "open_issues_and_pull_requests": repository.get("open_issues_count"),
        "language": repository.get("language"),
        "default_branch": repository.get("default_branch"),
        "created_at": repository.get("created_at"),
        "last_push_at": repository.get("pushed_at"),
        "is_fork": repository.get("fork"),
        "is_archived": repository.get("archived"),
    })
    try:
        contributors = _get_json(repo_url + "/stats/contributors")
        if isinstance(contributors, list):
            result["contributor_stats"] = "available"
            result["total_contributor_commits"] = sum(
                int(item.get("total", 0)) for item in contributors if isinstance(item, dict))
            login = result["candidate_login"]
            if login:
                match = next((item for item in contributors if isinstance(item, dict)
                              and isinstance(item.get("author"), dict)
                              and str(item["author"].get("login", "")).lower() == login), None)
                if match is not None:
                    result["candidate_login_commits"] = int(match.get("total", 0))
                    result["candidate_login_status"] = "matching GitHub login in repository statistics"
                else:
                    result["candidate_login_status"] = "login not listed in returned contributor statistics"
        else:
            result["contributor_stats"] = "processing"
    except HTTPError as exc:
        result["contributor_stats"] = "processing" if exc.code == 202 else "unavailable"
    except (URLError, OSError, ValueError, json.JSONDecodeError):
        result["contributor_stats"] = "unavailable"
    return result

