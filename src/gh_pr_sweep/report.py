"""English and Chinese Markdown summaries."""

LABELS = {
    "en": {"conflicts": "Conflicts", "human_review": "Human review needs a response",
           "checks_failed": "Failed checks", "cla_required": "CLA check needs attention",
           "waiting_maintainer": "Waiting for maintainers", "waiting_ci": "Waiting for CI",
           "draft": "Draft", "mergeability_unknown": "Mergeability remains unknown"},
    "zh": {"conflicts": "有冲突", "human_review": "人类评审待回复", "checks_failed": "检查失败",
           "cla_required": "CLA 检查需处理", "waiting_maintainer": "等待维护者", "waiting_ci": "等待 CI",
           "draft": "草稿", "mergeability_unknown": "合并状态仍未知"},
}


def escape(value):
    return str(value).replace("\\", "\\\\").replace("|", "\\|").replace("\n", " ").replace("\r", " ").replace("<", "&lt;").replace(">", "&gt;").replace("[", "\\[").replace("]", "\\]")


def markdown(rows, author, checked_at, lang="en"):
    if lang == "zh":
        lines = [f"# {escape(author)} 的 PR 巡检", "", f"检查时间 {checked_at}。共 {len(rows)} 个 PR。", "",
                 "| PR | 状态 | 失败检查 | 人类未回复线程 |", "|---|---|---|---|"]
    else:
        lines = [f"# PR sweep for {escape(author)}", "", f"Checked {checked_at}. {len(rows)} pull requests.", "",
                 "| PR | Status | Failed checks | Unanswered human threads |", "|---|---|---|---|"]
    for row in rows:
        status = ", ".join(LABELS[lang][category] for category in row["categories"])
        link = f"[{escape(row['repo'])} #{row['number']}]({row['url']})"
        lines.append(f"| {link} | {status} | {escape(', '.join(row['failed_checks']))} | {len(row['unanswered_human_threads'])} |")
    lines += ["", "判定依据为当前检查与评审对话。作者回复保留在 JSON 中，待合并状态不代表可以合并。" if lang == "zh"
              else "Triage uses current checks and review discussion. Author replies are included in JSON. Waiting status does not imply merge readiness."]
    return "\n".join(lines) + "\n"
