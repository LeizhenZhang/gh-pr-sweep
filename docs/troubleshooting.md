# Troubleshooting

## Authentication is missing

Set GH_TOKEN or GITHUB_TOKEN, or authenticate the GitHub CLI. The token needs read access to the selected repositories.

## Mergeability stays UNKNOWN

GitHub computes it lazily. Inspect the retry result and keep unknown states visible.

## A search exceeds 1000 results

The scanner fails explicitly at GitHub search limits; incomplete results are not reported as complete.

For a reproducible issue, include the installed version, relevant options, expected behavior and a small synthetic input.
