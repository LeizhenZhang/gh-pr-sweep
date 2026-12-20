# Getting started

## Install

```sh
python -m pip install gh-pr-sweep==0.1.0
```

Python >=3.10 is declared by the package metadata. See [validation](validation.md) for the interpreters and integrations actually tested.

## Run the first example

```sh
gh-pr-sweep scan --author YOUR_GITHUB_LOGIN \
  --json prs.jsonl --markdown prs.md
```

Replace YOUR_GITHUB_LOGIN and authenticate the GitHub CLI or provide the documented read token.

## Continue

Read the [user guide](guide.md) for the full behavior contract and the [troubleshooting guide](troubleshooting.md) for incomplete or failed outcomes.
