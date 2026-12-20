"""Read-only GitHub API access with bounded requests and complete pagination."""

import json
import os
import re
import shutil
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor


PAGE = "pageInfo { hasNextPage endCursor }"
COMMENT = "author { login } body createdAt url"
REVIEW = "author { login } state submittedAt body"
THREAD = f"id isResolved isOutdated path line comments(first:100) {{ {PAGE} nodes {{ {COMMENT} }} }}"
CHECK = """__typename
... on CheckRun { name status conclusion detailsUrl }
... on StatusContext { context state description targetUrl }"""
FIELDS = f"""number url title author {{ login }} headRefOid isDraft updatedAt
mergeable mergeStateStatus reviewDecision
reviews(first:100) {{ {PAGE} nodes {{ {REVIEW} }} }}
reviewThreads(first:100) {{ {PAGE} nodes {{ {THREAD} }} }}
comments(first:100) {{ {PAGE} nodes {{ {COMMENT} }} }}
commits(last:1) {{ nodes {{ commit {{ statusCheckRollup {{ state
contexts(first:100) {{ {PAGE} nodes {{ {CHECK} }} }} }} }} }} }}"""


def auth_token():
    for key in ("GH_TOKEN", "GITHUB_TOKEN"):
        if os.environ.get(key):
            return os.environ[key]
    gh = shutil.which("gh")
    if gh is None:
        raise RuntimeError("Set GH_TOKEN or GITHUB_TOKEN, or install gh and run gh auth login")
    result = subprocess.run([gh, "auth", "token"], capture_output=True, text=True, timeout=20)
    if result.returncode or not result.stdout.strip():
        raise RuntimeError("GitHub authentication failed. Run gh auth login or set GH_TOKEN")
    return result.stdout.strip()


class Client:
    def __init__(self, token=None, timeout=30):
        self._token = token if token is not None else auth_token()
        self.timeout = timeout

    def request(self, path, payload=None):
        request = urllib.request.Request(
            "https://api.github.com/" + path,
            data=json.dumps(payload).encode() if payload is not None else None,
            headers={"Authorization": "Bearer " + self._token,
                     "Accept": "application/vnd.github+json", "Content-Type": "application/json",
                     "User-Agent": "gh-pr-sweep", "X-GitHub-Api-Version": "2022-11-28"},
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                return json.load(response)
        except urllib.error.HTTPError as exc:
            raise RuntimeError(f"GitHub API returned HTTP {exc.code}. Check permissions and rate limits") from None
        except (urllib.error.URLError, TimeoutError, ValueError):
            raise RuntimeError("GitHub API request failed or returned invalid JSON") from None

    def graphql(self, query):
        response = self.request("graphql", {"query": query})
        if response.get("errors") or not response.get("data"):
            raise RuntimeError("GitHub GraphQL query failed. Check repository access and API limits")
        return response["data"]

    def search(self, author, state="open"):
        if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})", author):
            raise ValueError("Invalid GitHub author login")
        qualifier = {"open": "is:open", "closed": "is:closed", "merged": "is:merged", "all": ""}[state]
        query = f"is:pr author:{author} {qualifier}".strip()
        targets = []
        page = 1
        while True:
            endpoint = "search/issues?" + urllib.parse.urlencode({"q": query, "per_page": 100, "page": page})
            data = self.request(endpoint)
            if data.get("incomplete_results"):
                raise RuntimeError("GitHub search returned incomplete results. Retry later")
            if data["total_count"] > 1000:
                raise RuntimeError("GitHub search exceeds its 1000-result limit. Use a narrower state")
            for item in data["items"]:
                parsed = urllib.parse.urlparse(item["repository_url"])
                if parsed.netloc != "api.github.com" or not parsed.path.startswith("/repos/"):
                    raise RuntimeError("Unexpected repository URL in GitHub search response")
                repo = parsed.path.removeprefix("/repos/")
                targets.append({"repo": repo, "number": item["number"]})
            if len(targets) >= data["total_count"]:
                break
            if not data["items"]:
                raise RuntimeError("GitHub search pagination ended early. Retry the scan")
            page += 1
        unique = {(p["repo"], p["number"]): p for p in targets}
        return list(unique.values())

    @staticmethod
    def _pr_selection(target, selection):
        owner, name = target["repo"].split("/")
        return (f"repository(owner:{json.dumps(owner)},name:{json.dumps(name)})"
                f"{{pullRequest(number:{int(target['number'])}){{{selection}}}}}")

    def _pr_connection(self, target, name, fields, cursor):
        selection = f"{name}(first:100,after:{json.dumps(cursor)}){{ {PAGE} nodes{{ {fields} }} }}"
        data = self.graphql("query{" + self._pr_selection(target, selection) + "}")
        return data["repository"]["pullRequest"][name]

    @staticmethod
    def _extend(connection, fetch):
        seen = set()
        while connection.get("pageInfo", {}).get("hasNextPage"):
            cursor = connection["pageInfo"]["endCursor"]
            if not cursor or cursor in seen:
                raise RuntimeError("GitHub pagination did not advance")
            seen.add(cursor)
            page = fetch(cursor)
            connection["nodes"].extend(page["nodes"])
            connection["pageInfo"] = page["pageInfo"]

    def _hydrate(self, target, pr):
        for name, fields in (("reviews", REVIEW), ("comments", COMMENT), ("reviewThreads", THREAD)):
            self._extend(pr[name], lambda cursor: self._pr_connection(target, name, fields, cursor))
        for thread in pr["reviewThreads"]["nodes"]:
            def fetch_comments(cursor):
                data = self.graphql(
                    f"query{{node(id:{json.dumps(thread['id'])}){{... on PullRequestReviewThread{{"
                    f"comments(first:100,after:{json.dumps(cursor)}){{{PAGE} nodes{{{COMMENT}}}}}}}}}}}"
                )
                return data["node"]["comments"]
            self._extend(thread["comments"], fetch_comments)
        commits = pr.get("commits", {}).get("nodes", [])
        rollup = (commits[-1]["commit"].get("statusCheckRollup") or {}) if commits else {}
        contexts = rollup.get("contexts")
        if contexts is not None:
            def fetch_checks(cursor):
                selection = (f"commits(last:1){{nodes{{commit{{statusCheckRollup{{contexts(first:100,after:{json.dumps(cursor)})"
                             f"{{{PAGE} nodes{{{CHECK}}}}}}}}}}}}}")
                data = self.graphql("query{" + self._pr_selection(target, selection) + "}")
                latest = data["repository"]["pullRequest"]["commits"]["nodes"][-1]["commit"]["statusCheckRollup"]
                return latest["contexts"]
            self._extend(contexts, fetch_checks)
        return dict(pr, repo=target["repo"])

    def batch(self, targets):
        query = "query{" + " ".join(f"r{i}:" + self._pr_selection(p, FIELDS) for i, p in enumerate(targets)) + "}"
        data = self.graphql(query)
        rows = []
        for i, target in enumerate(targets):
            repository = data.get(f"r{i}")
            pr = repository.get("pullRequest") if repository else None
            if pr is None:
                raise RuntimeError(f"Pull request became unavailable: {target['repo']} #{target['number']}")
            rows.append(self._hydrate(target, pr))
        return rows

    def scan(self, author, state="open", retry_delay=3):
        targets = self.search(author, state)
        batches = [targets[i:i + 8] for i in range(0, len(targets), 8)]
        with ThreadPoolExecutor(max_workers=3) as pool:
            rows = [pr for batch in pool.map(self.batch, batches) for pr in batch]
        unknown = [{"repo": pr["repo"], "number": pr["number"]} for pr in rows if pr["mergeable"] == "UNKNOWN"]
        if unknown:
            time.sleep(retry_delay)
            refreshed = {}
            for start in range(0, len(unknown), 8):
                for pr in self.batch(unknown[start:start + 8]):
                    refreshed[(pr["repo"], pr["number"])] = pr
            rows = [refreshed.get((pr["repo"], pr["number"]), pr) for pr in rows]
        return rows
