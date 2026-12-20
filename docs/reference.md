# API and CLI reference

The import package is `gh_pr_sweep`. The following interfaces are taken from the current source declarations. See the [user guide](guide.md) for input contracts, outcome semantics and operational limits.

## Command entry points

| Command | Entry point |
|---|---|
| `gh-pr-sweep` | `gh_pr_sweep.cli:main` |

Run each command with `--help` for the installed version's argument list. The [guide](guide.md) contains complete invocation examples.

## Implementation modules

- [`gh_pr_sweep.__init__`](https://github.com/LeizhenZhang/gh-pr-sweep/blob/main/src/gh_pr_sweep/__init__.py)
- [`gh_pr_sweep.classify`](https://github.com/LeizhenZhang/gh-pr-sweep/blob/main/src/gh_pr_sweep/classify.py)
- [`gh_pr_sweep.cli`](https://github.com/LeizhenZhang/gh-pr-sweep/blob/main/src/gh_pr_sweep/cli.py)
- [`gh_pr_sweep.client`](https://github.com/LeizhenZhang/gh-pr-sweep/blob/main/src/gh_pr_sweep/client.py)
- [`gh_pr_sweep.report`](https://github.com/LeizhenZhang/gh-pr-sweep/blob/main/src/gh_pr_sweep/report.py)
