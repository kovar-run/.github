# `flow/`: the shared testing and documentation flow

The canonical files behind `./check` in every kovar-run repository. The rules are in the [testing policy](../policies/testing-policy.md) and the [documentation policy](../policies/documentation-policy.md).

| File | Copied to | What it is |
|---|---|---|
| [`check`](check) | `check` | the command |
| [`flow.py`](flow.py) | `.dev/flow/flow.py` | the shared checks and the step runner |
| [`packages.py`](packages.py) | `.dev/flow/packages.py` | publishes and fetches the packages between repositories |
| [`repositories.toml`](repositories.toml) | `.dev/flow/repositories.toml` | which repository holds what, and which others it needs |
| [`readme.py`](readme.py) | `.dev/flow/readme.py` | writes the list of repositories in every README |
| [`hard-rule.txt`](hard-rule.txt) | `.dev/flow/hard-rule.txt` and a section of `AGENTS.md` | faster than Rust, and never less safe; `./check rule` compares the section |
| [`merge.py`](merge.py) | `.dev/flow/merge.py` | runs `./check` on a pull request and merges it, with a record in the commit |
| [`round.py`](round.py) | nowhere: it runs here | lists old pins, old shared files, open pull requests, left branches and settled issues of all repositories |
| [`claude-settings.json`](claude-settings.json) | `.claude/settings.json` | Claude Code adds no line of its own to commits and pull requests |
| [`mac.py`](mac.py) | nowhere: it runs on a Mac of the project | tests `kovar` and `conformance` on macOS after a merge or when a pull request has the label `macos`, reports as the commit status `macos` |
| [`packages.yml`](packages.yml) | `.github/workflows/packages.yml` | the CI job that publishes, only where `.dev/packages.toml` has `[[publish]]` with `files`; `sync.py` writes its paths |
| [`check.yml`](check.yml) | `.github/workflows/check.yml` | the CI job that is started by hand, unless the repository sets `own_workflow = true` |
| [`sync.py`](sync.py) | not copied | copies these files, the policies, `CONTRIBUTING.md`, `SECURITY.md` and the pull request template |
| [`tests/`](tests) | not copied | tests for both programs |

The files are copied instead of called as a reusable workflow, so that `./check` works offline and without access to this repository.

## Change something shared

1. Change it here with a test, and run `./check`.
2. After the merge into `dev`, run `python3 flow/sync.py ../*/` from a clone that sits beside the others, and open one pull request per repository that changed.
3. `python3 flow/sync.py --check ../*/` lists clones that are behind.

## Give code to another repository

The rules are in the [repositories policy](../policies/repositories-policy.md). In the repository that owns the code, `.dev/packages.toml` says what is in the package:

```toml
[[publish]]
name = "spec-tools"            # also under `packages` in repositories.toml
version = "0.3.0"              # the coming version; CI adds `-dev.<number>`
about = "the grammar and the reference parser"
files = ["grammar/*", "tools/kovar_ref/*.py"]   # `*` also matches `/`
# root = "src"                 # taken off the front of every path
# local = true                 # never uploaded, from a clone only
# build = "cargo build …"      # with `local`: run at the pinned commit, and `files` is what it makes
# sources = ["compiler/*"]     # with `build`: a new version is made only when one of these changes
# built = true                 # instead of `files`: a workflow publishes a folder with --folder
```

In the one that uses it:

```toml
[[use]]
name = "spec-tools"
# executable = ["kovar"]       # files that are programs
```

Then run `python3 .dev/flow/packages.py update spec-tools`, commit the lock, and read the files in `.packages/spec-tools/`. A repository with `own_workflow = true` adds `packages: read` and `GITHUB_TOKEN` to its `check.yml`, as in the one here.

## Add the flow to a repository

1. Add it to `repositories.toml`, and run `python3 flow/sync.py ../<repository>`. It also starts `.dev/flow.toml`.
2. Add the repository's tests as `[[step]]` entries in `.dev/flow.toml`. `docs.skip` takes file patterns whose Markdown is not checked, for imported history; `data.skip` does the same for JSON and TOML files.
3. If the repository holds code that has to be fast, name it, and a branch that touches it needs a `Speed:` line ([performance policy](../policies/performance-policy.md)):

   ```toml
   [speed]
   paths = ["src/*"]   # file patterns; `*` also matches `/`
   ```

4. Write `.docs/testing.md` and `.docs/documentation.md`, link both from the README and `AGENTS.md`, and run `./check`.
