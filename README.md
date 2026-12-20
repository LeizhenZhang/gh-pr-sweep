# gh-pr-sweep

Inspect a GitHub user's pull requests across repositories. Produce JSON Lines
and an English or Chinese Markdown report with merge conflicts, unanswered human
reviews, bot threads, failed checks, CLA checks and draft status.

## Install

```sh
pip install gh-pr-sweep
```

Python 3.10 or later is required. The package uses the Python standard library.

## Authenticate

Set `GH_TOKEN` or `GITHUB_TOKEN`. When both are set, `GH_TOKEN` takes precedence.
Otherwise, install the GitHub CLI, ensure `gh` is in `PATH`, and run `gh auth login`.
The scanner reads its token with `gh auth token`. Tokens stay in process memory.
Your token needs read access to the repositories you want to inspect.

## Scan

```sh
gh-pr-sweep scan --author your-login --json prs.jsonl --markdown prs.md
gh-pr-sweep scan --author your-login --markdown prs-zh.md --lang zh
gh-pr-sweep scan --author your-login --state merged
```

The default state is `open`. Other choices are `closed`, `merged` and `all`.
JSON Lines go to standard output when `--json` is omitted. The summary goes to
standard error. Reports contain discussion excerpts and should be shared according
to the repositories' visibility and your intended audience.

The scanner uses REST search followed by batches of eight GraphQL pull requests,
with up to three simultaneous batches. Reviews, threads, thread replies, general
comments and check contexts are paginated. `UNKNOWN` mergeability is retried once
after three seconds because GitHub computes it lazily. A scan exceeding GitHub's
1000 search-result limit or returning incomplete search results fails explicitly.

## Triage rules

- Conflicting mergeability or a dirty merge state requires conflict resolution.
- An unresolved human thread needs a response when its latest human reviewer
  comment has no later reply from the PR author in the same thread.
- Outstanding human change requests also need a response when no later author
  discussion comment is present. The outstanding change request remains visible
  in `changes_requested_by` after an author response.
- Failed checks include their names. Failed checks whose names contain `cla` or
  `contributor license` receive a separate CLA category for manual verification.
- Drafts, pending CI and mergeability that remains unknown are shown separately.
- PRs with no detected action are marked as waiting for maintainers.

Bot names are detected with the substrings `bot`, `coderabbit`, `copilot` and
`agent`. This heuristic can misclassify a human login. Author discussion comments
are included in JSON so existing replies can be reviewed before taking action.
A general reply is only a response heuristic and does not establish that every
review request is resolved. CLA name matching identifies a failing check and
requires a person to determine whether a signature is missing.

Exit code 0 means the scan completed, including scans with action items. Exit code
2 means authentication, API access, pagination or output writing failed. The tool
uses read-only API queries. It creates local reports and makes no PR updates.

## Development

```sh
pip install -e . pytest
python -m pytest -q
gh-pr-sweep --version
```

Tests use a hand-written fixture with synthetic identities and comments. Network
calls are mocked.

MIT license. Copyright (c) 2026 Leizhen Zhang.
