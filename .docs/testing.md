# Testing in kovar-run/.github

```sh
./check          # everything that runs before a merge
./check --list   # the checks and steps by name
```

It needs Python 3.11 or newer and git. The rules for all repositories are in the [testing policy](policies/testing-policy.md).

## What is tested today

| Step | Where | What it proves |
|---|---|---|
| `flow` | `flow/tests/` | the shared checks find each kind of mistake and accept correct files; the sync tool copies, detects edits and respects `own_workflow`; a slow step is left out only when nothing that it tests has changed; the merge tool merges only the commit that it checked; packages have one form and come back only with their digest; files in the wrong repository are found; every README lists the repositories |
| `sync` | `flow/sync.py --check .` | the copies in this repository match the canonical files |

The shared checks cover links and anchors, code blocks, the layout in `AGENTS.md`, that files are in the repository that owns them, pinned packages, the list of repositories in the README, the hard rule in `AGENTS.md`, JSON and TOML syntax, task states, secrets and the files copied from [`.github`](https://github.com/kovar-run/.github). `./check --org ..` also follows links into the other repositories when their clones sit beside this one.

## Add a test

1. For a shared check, add a passing and a failing example to `flow/tests/test_flow.py` first.
2. Change `flow/flow.py`, then run `python3 flow/sync.py .` so this repository uses the new version, and `./check`.
3. After the merge, sync the other repositories ([`flow/README.md`](../flow/README.md)). Run the new check in them before the merge, because a stricter check can fail there.

## What comes later

| When | Tests |
|---|---|
| stage 1 | issue and pull request flow, DCO and commit checks (in place) |
| public launch | `check` becomes a required status once branch protection is available |

Stages are those of the [build plan](https://github.com/kovar-run/kovar/blob/dev/plan/05-stages.md).
