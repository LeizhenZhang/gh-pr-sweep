"""Conservative triage using review conversation and current checks."""


def is_bot(login):
    return any(part in login.lower() for part in ("bot", "coderabbit", "copilot", "agent"))


def login(comment):
    return (comment.get("author") or {}).get("login", "")


def summarize(pr):
    author = login(pr)
    author_key = author.casefold()
    unresolved = [t for t in pr["reviewThreads"]["nodes"] if not t["isResolved"]]
    human_threads, bot_threads, unanswered = [], [], []
    for thread in unresolved:
        comments = sorted(thread["comments"]["nodes"], key=lambda c: c.get("createdAt", ""))
        human = [c for c in comments if login(c) and login(c).casefold() != author_key and not is_bot(login(c))]
        if human:
            human_threads.append(thread)
            last = human[-1].get("createdAt", "")
            replied = any(login(c).casefold() == author_key and c.get("createdAt", "") > last for c in comments)
            if not replied:
                unanswered.append({"path": thread.get("path"), "line": thread.get("line"),
                                   "reviewer": login(human[-1]), "url": human[-1].get("url")})
        elif any(is_bot(login(c)) for c in comments):
            bot_threads.append(thread)
    author_comments = [c for c in pr["comments"]["nodes"] if login(c).casefold() == author_key]
    commits = pr.get("commits", {}).get("nodes", [])
    rollup = (commits[-1]["commit"].get("statusCheckRollup") or {}) if commits else {}
    checks = rollup.get("contexts", {}).get("nodes", [])
    failures = [c.get("name") or c.get("context") for c in checks
                if c.get("conclusion") in {"FAILURE", "TIMED_OUT", "ACTION_REQUIRED", "CANCELLED", "STARTUP_FAILURE", "STALE"}
                or c.get("state") in {"ERROR", "FAILURE"}]
    pending = [c.get("name") or c.get("context") for c in checks
               if c.get("status") in {"QUEUED", "IN_PROGRESS", "WAITING", "PENDING", "REQUESTED"}
               or c.get("state") == "PENDING"]
    cla = [name for name in failures if any(k in name.lower() for k in ("cla", "contributor license"))]
    latest_review = {}
    for review in sorted(pr["reviews"]["nodes"], key=lambda r: r.get("submittedAt") or ""):
        reviewer = login(review)
        if reviewer and reviewer.casefold() != author_key and not is_bot(reviewer):
            if review["state"] in {"APPROVED", "CHANGES_REQUESTED", "DISMISSED"}:
                latest_review[reviewer.casefold()] = review
    requests = [r for r in latest_review.values() if r["state"] == "CHANGES_REQUESTED"]
    # Keep author discussion context visible. A reply is evidence of a response,
    # while the platform's CHANGES_REQUESTED gate remains visible independently.
    unanswered_requests = [r for r in requests if not any(
        c.get("createdAt", "") > (r.get("submittedAt") or "") for c in author_comments
    )]
    categories = []
    if pr["mergeable"] == "CONFLICTING" or pr["mergeStateStatus"] == "DIRTY":
        categories.append("conflicts")
    if unanswered or unanswered_requests:
        categories.append("human_review")
    if failures:
        categories.append("checks_failed")
    if cla:
        categories.append("cla_required")
    if pr["isDraft"]:
        categories.append("draft")
    if pr["mergeable"] == "UNKNOWN":
        categories.append("mergeability_unknown")
    if not categories:
        categories.append("waiting_ci" if pending else "waiting_maintainer")
    return {
        "repo": pr["repo"], "number": pr["number"], "url": pr["url"], "title": pr["title"],
        "head": pr["headRefOid"], "draft": pr["isDraft"], "mergeable": pr["mergeable"],
        "merge_state": pr["mergeStateStatus"], "review_decision": pr.get("reviewDecision"),
        "categories": categories, "unresolved_human_threads": len(human_threads),
        "unresolved_bot_threads": len(bot_threads), "unanswered_human_threads": unanswered,
        "changes_requested_by": [login(r) for r in requests],
        "failed_checks": failures, "pending_checks": pending, "cla_checks": cla,
        "author_comments": [{"body": c["body"], "url": c["url"], "created_at": c["createdAt"]} for c in author_comments],
    }
