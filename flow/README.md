# `flow/`: the shared testing and documentation flow

The canonical files behind `./check` in every kovar-run repository. The rules are in the [testing policy](../policies/testing-policy.md) and the [documentation policy](../policies/documentation-policy.md).

| File | Copied to | What it is |
|---|---|---|
| [`check`](check) | `check` | the command |
| [`flow.py`](flow.py) | `.dev/flow/flow.py` | the shared checks and the step runner |
| [`check.yml`](check.yml) | `.github/workflows/check.yml` | the CI job, unless the repository sets `own_workflow = true` |
| [`sync.py`](sync.py) | not copied | copies these files, the policies, `CONTRIBUTING.md`, `SECURITY.md` and the pull request template |
| [`tests/`](tests) | not copied | tests for both programs |

The files are copied instead of called as a reusable workflow, so that `./check` works offline and without access to this repository.

## Change something shared

1. Change it here with a test, and run `./check`.
2. After the merge into `dev`, run `python3 flow/sync.py ../*/` from a clone that sits beside the others, and open one pull request per repository that changed.
3. `python3 flow/sync.py --check ../*/` lists clones that are behind.

## Add the flow to a repository

1. Run `python3 flow/sync.py ../<repository>`. It also starts `.dev/flow.toml`.
2. Add the repository's tests as `[[step]]` entries in `.dev/flow.toml`. `docs.skip` takes file patterns whose Markdown is not checked, for imported history; `data.skip` does the same for JSON and TOML files.
3. If the repository holds code that has to be fast, name it, and a branch that touches it needs a `Speed:` line ([performance policy](../policies/performance-policy.md)):

   ```toml
   [speed]
   paths = ["src/*"]   # file patterns; `*` also matches `/`
   ```

4. Write `.docs/testing.md` and `.docs/documentation.md`, link both from the README and `AGENTS.md`, and run `./check`.
