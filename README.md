# gh-pr-sweep

<picture>
  <source media="(max-width: 600px)" srcset="https://raw.githubusercontent.com/LeizhenZhang/gh-pr-sweep/main/docs/assets/banner-mobile.svg">
  <img src="https://raw.githubusercontent.com/LeizhenZhang/gh-pr-sweep/main/docs/assets/banner.svg" alt="gh-pr-sweep: Turn scattered PR states into a review queue.">
</picture>

[![Documentation Status](https://github.com/LeizhenZhang/gh-pr-sweep/actions/workflows/docs.yml/badge.svg)](https://leizhenzhang.github.io/gh-pr-sweep/) [![Tests](https://github.com/LeizhenZhang/gh-pr-sweep/actions/workflows/test.yml/badge.svg)](https://github.com/LeizhenZhang/gh-pr-sweep/actions/workflows/test.yml) [![PyPI version](https://img.shields.io/pypi/v/gh-pr-sweep?color=475569)](https://pypi.org/project/gh-pr-sweep/) [![Python requirement](https://img.shields.io/badge/Python-%3E%3D3.10-3776AB?logo=python&logoColor=white)](https://github.com/LeizhenZhang/gh-pr-sweep/blob/main/pyproject.toml) [![License](https://img.shields.io/github/license/LeizhenZhang/gh-pr-sweep)](https://github.com/LeizhenZhang/gh-pr-sweep/blob/main/LICENSE)

[![Release History](https://img.shields.io/badge/%E2%9C%8D%EF%B8%8F_Release_History%21--None.svg?style=social&logo=github)](https://github.com/LeizhenZhang/gh-pr-sweep/releases) [![GitHub stars](https://img.shields.io/github/stars/LeizhenZhang/gh-pr-sweep?style=social)](https://github.com/LeizhenZhang/gh-pr-sweep/stargazers)

[Documentation](https://leizhenzhang.github.io/gh-pr-sweep/) · [Quick start](#quick-start) · [User guide](https://leizhenzhang.github.io/gh-pr-sweep/guide/) · [API reference](https://leizhenzhang.github.io/gh-pr-sweep/reference/) · [Examples](https://leizhenzhang.github.io/gh-pr-sweep/examples/) · [Release history](https://github.com/LeizhenZhang/gh-pr-sweep/releases)

Inspect GitHub pull requests and summarize review and CI work.

## What it does

- Read pull-request conversations and checks.
- Classify conflicts, review replies and waiting states.
- Write English or Chinese reports without modifying PRs.

## Install

```sh
python -m pip install gh-pr-sweep==0.1.0
```

Python >=3.10 is declared by the package metadata. See [validation](https://leizhenzhang.github.io/gh-pr-sweep/validation/) for the interpreters and integrations actually tested.

## Quick start

```sh
gh-pr-sweep scan --author YOUR_GITHUB_LOGIN \
  --json prs.jsonl --markdown prs.md
```

Replace YOUR_GITHUB_LOGIN and authenticate the GitHub CLI or provide the documented read token.

## How it works

<picture>
  <source media="(max-width: 600px)" srcset="https://raw.githubusercontent.com/LeizhenZhang/gh-pr-sweep/main/docs/assets/workflow-mobile.svg">
  <img src="https://raw.githubusercontent.com/LeizhenZhang/gh-pr-sweep/main/docs/assets/workflow.svg" alt="gh-pr-sweep workflow">
</picture>

## Documentation

| Start here | What you will find |
|---|---|
| [Getting started](https://leizhenzhang.github.io/gh-pr-sweep/getting-started/) | Installation, first run and environment requirements |
| [User guide](https://leizhenzhang.github.io/gh-pr-sweep/guide/) | Project-specific behavior, options and supported inputs |
| [API and CLI reference](https://leizhenzhang.github.io/gh-pr-sweep/reference/) | Source-derived interfaces and command entry points |
| [Examples](https://leizhenzhang.github.io/gh-pr-sweep/examples/) | Runnable examples and configuration recipes |
| [Validation and limits](https://leizhenzhang.github.io/gh-pr-sweep/validation/) | Actual checks and compatibility boundaries |
| [Troubleshooting](https://leizhenzhang.github.io/gh-pr-sweep/troubleshooting/) | Common failure states and what to inspect |
| [Release history](https://github.com/LeizhenZhang/gh-pr-sweep/blob/main/CHANGELOG.md) | Published version history and unreleased changes |

## Release status

Current PyPI release: **0.1.0**. Install from PyPI with the command above.

Documentation follows the current `main` branch. Version-tagged source is available from [GitHub Releases](https://github.com/LeizhenZhang/gh-pr-sweep/releases).

## Contributing

See [CONTRIBUTING.md](https://github.com/LeizhenZhang/gh-pr-sweep/blob/main/CONTRIBUTING.md) for local checks, documentation builds and issue guidance.

## License

[MIT License](https://github.com/LeizhenZhang/gh-pr-sweep/blob/main/LICENSE). Copyright (c) 2026 Leizhen Zhang.
