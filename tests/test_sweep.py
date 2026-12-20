import copy
import io
import json
import urllib.error
from pathlib import Path
from unittest.mock import Mock

import pytest

from gh_pr_sweep.classify import is_bot, summarize
from gh_pr_sweep.cli import main
from gh_pr_sweep.client import Client, auth_token
from gh_pr_sweep.report import markdown


@pytest.fixture
def pr():
    return json.loads((Path(__file__).parent / "fixtures/pull_request.json").read_text())


def comment(login, time="2026-01-02T00:00:00Z"):
    return {"author": {"login": login}, "createdAt": time, "body": "Synthetic reply", "url": "https://example.com/reply"}


def test_unanswered_human_and_author_reply(pr):
    assert summarize(pr)["categories"] == ["human_review"]
    pr["reviewThreads"]["nodes"][0]["comments"]["nodes"].append(comment("contributor"))
    row = summarize(pr)
    assert row["categories"] == ["waiting_maintainer"]
    assert row["unresolved_human_threads"] == 1
    assert not row["unanswered_human_threads"]


def test_new_human_reply_requires_response(pr):
    comments = pr["reviewThreads"]["nodes"][0]["comments"]["nodes"]
    comments.extend([comment("contributor"), comment("reviewer", "2026-01-03T00:00:00Z")])
    assert summarize(pr)["categories"] == ["human_review"]


@pytest.mark.parametrize("name", ["build-bot", "coderabbitai", "Copilot", "agent-review"])
def test_bot_threads(pr, name):
    assert is_bot(name)
    pr["reviewThreads"]["nodes"][0]["comments"]["nodes"][0]["author"]["login"] = name
    row = summarize(pr)
    assert row["unresolved_bot_threads"] == 1
    assert row["categories"] == ["waiting_maintainer"]


def test_failed_checks_conflict_cla_and_draft(pr):
    pr["isDraft"] = True
    pr["mergeable"] = "CONFLICTING"
    contexts = pr["commits"]["nodes"][0]["commit"]["statusCheckRollup"]["contexts"]["nodes"]
    contexts.extend([{"name": "unit", "status": "COMPLETED", "conclusion": "FAILURE"},
                     {"context": "CLA assistant", "state": "FAILURE"}])
    row = summarize(pr)
    assert row["categories"] == ["conflicts", "human_review", "checks_failed", "cla_required", "draft"]
    assert row["failed_checks"] == ["unit", "CLA assistant"]


def test_author_general_comment_retained(pr):
    pr["reviewThreads"]["nodes"] = []
    pr["reviews"]["nodes"] = [{"author": {"login": "reviewer"}, "state": "CHANGES_REQUESTED", "submittedAt": "2026-01-01T00:00:00Z", "body": "Please explain"}]
    assert summarize(pr)["categories"] == ["human_review"]
    pr["comments"]["nodes"].append(comment("contributor"))
    row = summarize(pr)
    assert row["categories"] == ["waiting_maintainer"]
    assert row["changes_requested_by"] == ["reviewer"]
    assert row["author_comments"][0]["body"] == "Synthetic reply"


def test_pending_and_unknown(pr):
    pr["reviewThreads"]["nodes"] = []
    checks = pr["commits"]["nodes"][0]["commit"]["statusCheckRollup"]["contexts"]["nodes"]
    checks[0].update(status="IN_PROGRESS", conclusion=None)
    assert summarize(pr)["categories"] == ["waiting_ci"]
    pr["mergeable"] = "UNKNOWN"
    assert summarize(pr)["categories"] == ["mergeability_unknown"]


def test_unknown_mergeability_retried(pr, monkeypatch):
    client = Client("test-only-token")
    monkeypatch.setattr(client, "search", Mock(return_value=[{"repo": "example/project", "number": 7}]))
    unknown = dict(pr, mergeable="UNKNOWN")
    batch = Mock(side_effect=[[unknown], [pr]])
    monkeypatch.setattr(client, "batch", batch)
    sleep = Mock()
    monkeypatch.setattr("gh_pr_sweep.client.time.sleep", sleep)
    assert client.scan("contributor")[0]["mergeable"] == "MERGEABLE"
    assert batch.call_count == 2
    sleep.assert_called_once_with(3)


def test_rest_search_pagination(monkeypatch):
    client = Client("test-only-token")
    item = lambda n: {"repository_url": "https://api.github.com/repos/example/project", "number": n}
    request = Mock(side_effect=[{"total_count": 101, "items": [item(n) for n in range(100)]},
                                {"total_count": 101, "items": [item(100)]}])
    monkeypatch.setattr(client, "request", request)
    assert len(client.search("contributor")) == 101
    assert "page=2" in request.call_args.args[0]
    request.side_effect = None
    request.return_value = {"total_count": 1001}
    with pytest.raises(RuntimeError, match="1000"):
        client.search("contributor")


def test_graphql_batch_and_nested_pagination(pr, monkeypatch):
    client = Client("test-only-token")
    pr["reviewThreads"]["pageInfo"] = {"hasNextPage": True, "endCursor": "thread-page-1"}
    pr["reviewThreads"]["nodes"][0]["comments"]["pageInfo"] = {"hasNextPage": True, "endCursor": "comment-page-1"}
    pr["commits"]["nodes"][0]["commit"]["statusCheckRollup"]["contexts"]["pageInfo"] = {"hasNextPage": True, "endCursor": "checks-page-1"}
    done = {"hasNextPage": False, "endCursor": None}

    def graphql(query):
        assert query.count("{") == query.count("}")
        if "r0:" in query:
            return {"r0": {"pullRequest": copy.deepcopy(pr)}}
        if "thread-page-1" in query:
            return {"repository": {"pullRequest": {"reviewThreads": {"nodes": [], "pageInfo": done}}}}
        if "comment-page-1" in query:
            return {"node": {"comments": {"nodes": [comment("contributor")], "pageInfo": done}}}
        if "checks-page-1" in query:
            return {"repository": {"pullRequest": {"commits": {"nodes": [{"commit": {"statusCheckRollup": {"contexts": {"nodes": [{"context": "extra", "state": "SUCCESS"}], "pageInfo": done}}}}]}}}}
        raise AssertionError(query)

    monkeypatch.setattr(client, "graphql", graphql)
    row = client.batch([{"repo": "example/project", "number": 7}])[0]
    assert not summarize(row)["unanswered_human_threads"]
    assert len(row["commits"]["nodes"][0]["commit"]["statusCheckRollup"]["contexts"]["nodes"]) == 2


def test_http_and_graphql_errors_hide_tokens(monkeypatch):
    client = Client("sensitive-test-value")
    error = urllib.error.HTTPError("https://api.github.com/graphql", 403, "denied", {}, None)
    monkeypatch.setattr("urllib.request.urlopen", Mock(side_effect=error))
    with pytest.raises(RuntimeError) as exc:
        client.request("graphql", {})
    assert "sensitive-test-value" not in str(exc.value)
    monkeypatch.setattr(client, "request", Mock(return_value={"errors": [{"message": "test"}]}))
    with pytest.raises(RuntimeError, match="GraphQL"):
        client.graphql("query{}")


def test_environment_auth_precedence(monkeypatch):
    monkeypatch.setenv("GH_TOKEN", "first")
    monkeypatch.setenv("GITHUB_TOKEN", "second")
    assert auth_token() == "first"
    monkeypatch.delenv("GH_TOKEN")
    assert auth_token() == "second"


def test_gh_auth_fallback(monkeypatch):
    monkeypatch.delenv("GH_TOKEN", raising=False)
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    monkeypatch.setattr("shutil.which", lambda name: "/example/gh")
    run = Mock(return_value=Mock(returncode=0, stdout="test-value\n"))
    monkeypatch.setattr("subprocess.run", run)
    assert auth_token() == "test-value"
    monkeypatch.setattr("shutil.which", lambda name: None)
    with pytest.raises(RuntimeError, match="Set GH_TOKEN"):
        auth_token()


def test_markdown_and_cli(pr, monkeypatch, tmp_path, capsys):
    row = summarize(pr)
    assert "Human review" in markdown([row], "contributor", "now")
    assert "人类评审待回复" in markdown([row], "contributor", "now", "zh")
    monkeypatch.setattr("gh_pr_sweep.cli.Client", lambda: Mock(scan=Mock(return_value=[pr])))
    output = tmp_path / "report.jsonl"
    md = tmp_path / "report.md"
    assert main(["scan", "--author", "contributor", "--json", str(output), "--markdown", str(md), "--lang", "zh"]) == 0
    assert json.loads(output.read_text())["number"] == 7
    assert "人类评审待回复" in md.read_text()
