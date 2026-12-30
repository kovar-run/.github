# Testing policy

Every repository has **one check command**, and nothing is merged without it:

```sh
./check                       # everything: shared checks, then this repository's steps
./check --list                # what there is to run
./check links modules         # only the named checks
./check --org ..              # also follow links into sibling clones
./check --commits origin/dev  # also check sign-offs and commit messages, as before a merge
```

It needs Python 3.11 or newer and git. A repository that needs more says so in `.dev/setup.md`.

## What `./check` runs

| Part | Where it is defined | What it covers |
|---|---|---|
| Shared checks | `.dev/flow/flow.py`, copied from [`kovar-run/.github` `flow/`](https://github.com/kovar-run/.github/tree/dev/flow) | required files, links and anchors, code blocks, the layout in `AGENTS.md`, JSON and TOML syntax, task states, secrets, unedited shared files |
| Commits, with `--commits` | the same file | sign-off, subject, and a `Speed:` line when a branch changes code that has to be fast |
| Repository steps | `[[step]]` in `.dev/flow.toml` | the repository's own tests: unit tests, fixtures, builds, consistency tests |

A step has a `name`, an `about` line, the command to `run` and the tools it `needs`:

```toml
[[step]]
name = "modules"
about = "every std module has a design section and a source folder"
run = "python3 -m unittest discover -s tests"
needs = ["python3"]
```

A missing tool fails the step. It is never skipped quietly. A slow step can also have `ignore`, see [Merge](#merge).

## What to test

1. **A change comes with its test.** A bug fix starts with a test that fails without the fix. A new rule, module, package or format comes with the test that would notice if it broke.
2. **Test at the right place.** Language rules are tested by fixtures in `conformance`, protocols by models in `verification`, a library or tool by tests beside it. Do not test the same rule twice in two repositories.
3. **Documents are tested too.** A table that must agree with another file (a catalogue and its folders, a module list and its docs) has a consistency test.
4. **Tests are deterministic.** No network, no clock, no order dependence. A test that needs randomness prints its seed.
5. **A failing test is fixed or the change is reverted.** Never skip, disable or loosen a test to get a green run. A test that is wrong is corrected in its own commit, with the reason.

`.docs/testing.md` in each repository says what is tested there today, how to add a test, and which kinds of test arrive at which stage of the build plan.

## How the kinds of test grow

| From | Added |
|---|---|
| Gate 0 (stage 1) | consistency tests in every repository; grammar, ambiguity corpus and fixtures; TLA FAST; compiler unit tests |
| 0.1 (stage 2) | book and docs examples run on the interpreter; parser fuzzing |
| 0.2 (stage 3) | interpreter compared with native code; golden diagnostics |
| 0.3 (stage 4) | `kovar test` for std: unit, doc, law and snapshot tests; determinism checks |
| 0.4 and later | `kovar test --explore` for concurrency; driver and provider suites for batteries; benchmarks with regression limits |

## Where the checks run

Every minute on GitHub costs money in a private repository, and standard runners are free in a public one. So each system is tested where that is free, and GitHub runs only what we have no machine for (decided by Avaye on 24 December 2026):

| System | Where | When |
|---|---|---|
| Linux on x86-64 | the machine of who merges, for agents their own session | before every merge, all of `./check` |
| Linux on ARM | the same machine, in `qemu`; and the processor of the Mac | with `./check` of `kovar`, when `qemu-user-static` is installed |
| macOS | a Mac of the project, in the background | within minutes after a merge that changed code, and whenever somebody asks |
| Windows | GitHub Actions | every night after a day with changes, and by hand |

### Merge

```sh
git fetch origin && git merge origin/dev      # or rebase a branch that only you use
git push
python3 .dev/flow/merge.py 42                 # ./check --commits, then merge pull request 42
```

- **`merge.py` is the only way to merge into `dev`.** It refuses a commit that is not pushed, a branch without the newest `dev`, and a failing `./check`. It merges exactly the commit that it checked.
- **`--join` keeps the commits of the branch** instead of making one of them, for a branch that joins other pull requests ([branching](branching-and-release.md)). They cannot be corrected later, so it refuses the branch if any of them, merge commits too, has another author, committer, sign-off or co-author than the owner, or brings a secret. It takes no draft.
- **The record is in the commit.** The message on `dev` ends with `Checked: ./check on <commit> with dev <commit>, Linux x86_64`. A commit without that line was not checked.
- **Until 31 December 2026 an Apple processor can check `kovar` in two halves** (Avaye, 27 December 2026). All of `./check` runs with `merge.py` in a native ARM container, and the record says `Linux aarch64`. Before that, format, lint, tests, speed and conformance run in an x86-64 container, without `large_blocks_grow_without_a_copy` and `large_blocks_keep_what_is_in_them`: Rosetta itself cannot start under their small `ulimit -v`. Both run on ARM. The pull request says so. After that day the whole `./check` runs on x86-64 again.
- **When others merge during a long check**, it goes on if no file conflicts, and the record says so. The next check tests both together. If a file conflicts, `merge.py` names it and merges nothing.
- Work in a draft pull request and push as often as you like: nothing runs on GitHub.
- **Fewer and larger pull requests.** Notes, task states and session logs go with the code that they are about. `./check` of `kovar` takes many minutes, so several finished branches go in together.
- **A slow step names what cannot change its result.** With `--commits`, `./check` leaves the step out when a branch changes nothing else, and says so:

  ```toml
  [[step]]
  name = "tests"
  run = "cargo test --workspace"
  ignore = [".tasks/*", ".dev/sessions/*"]   # file patterns; `*` also matches `/`
  ```

### Other systems

- A run that fails on `dev`, on Windows or on the Mac, opens an issue. The lead of the repository takes it before other work.
- Who changes something that depends on the system (paths, line ends, processes, the processor) starts the Windows workflow by hand on the branch before the merge, and asks for a run on the Mac.
- **Ask for a run on the Mac** for any open pull request of `kovar` and `conformance`, as often as you need. The Mac looks every ten minutes, tests one commit after the other, and waits while it runs on its battery:

  ```sh
  gh api -X POST repos/kovar-run/kovar/issues/42/labels -f 'labels[]=macos'   # pull request 42, pushed
  gh api repos/kovar-run/kovar/commits/$(git rev-parse HEAD)/statuses --jq '.[0] | .state + ": " + .description'   # the answer, later
  ```

  The job is [`flow/mac.py`](https://github.com/kovar-run/.github/blob/dev/flow/mac.py) in `.github`. A step that fails runs once more after five minutes, because the Mac can be short of memory or asleep. A step that passes only then is named in the status: find out why when it happens again.
- Before a release into `main`, all systems pass on the commit that is released.

### Workflows on GitHub

- What still runs there: Windows, and `packages`, which publishes a package after a merge. That one needs a token that only GitHub has. It takes one minute on the cheapest runner, $0.002.
- Every other workflow starts by hand only, for a machine that somebody does not have.
- Actions are pinned to a commit. A job has read access only, unless it publishes a package or opens an issue.
- Long jobs (fuzzing, full model checking, benchmarks) run by hand.
