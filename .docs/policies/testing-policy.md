# Testing policy

Every repository has **one check command**, and CI runs exactly that command:

```sh
./check                       # everything: shared checks, then this repository's steps
./check --list                # what there is to run
./check links modules         # only the named checks
./check --org ..              # also follow links into sibling clones
./check --commits origin/dev  # also check sign-offs and commit messages, as CI does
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

A missing tool fails the step. It is never skipped quietly. A slow step can also have `ignore`, see [CI](#ci).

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

## CI

Every minute in a private repository costs money, and a job is rounded up to a whole minute. Of the first $27, 84% went to `kovar`, more than half of it to Windows and ARM on every push. So:

- One job, `check`, on every pull request into `dev` or `main` that is **ready for review**. Nothing runs on a draft, and nothing runs on a push to `dev`, because the pull request already ran. A newer push cancels the older run.
- **Work in a draft, and mark it ready once.** Open the pull request as a draft, push as often as you like, and run `./check --commits origin/dev` on your own machine. Mark it ready when that passes and you want to merge. If CI then fails, make it a draft again, find the cause on your own machine, and mark it ready with the fix.
- **A skipped `check` is not a pass.** GitHub shows it on a draft. Merge only when `check` ran on the last commit and is green.
- **Fewer and larger pull requests.** Notes, task states and session logs go with the code that they are about. Small changes that belong together are one pull request.
- It uses the 1-core Linux runner, which costs a third of the 2-core one. A 2-core Linux runner is for a check that needs it. Windows costs almost twice as much as that, and macOS ten times.
- **Other systems and long jobs run on a schedule:** Windows and ARM at most once a day and only after a change, macOS once a month, and all of them on a pull request into `main`. Fuzzing, full model checking and benchmarks do so too. A scheduled job that fails opens an issue, and the lead of the repository takes that issue before other work. Who changes something that depends on the system starts the workflow by hand on the branch before the merge.
- **A slow step names what cannot change its result.** With `--commits`, `./check` leaves the step out when a branch changes nothing else, and says so:

  ```toml
  [[step]]
  name = "tests"
  run = "cargo test --workspace"
  ignore = [".tasks/*", ".dev/sessions/*"]   # file patterns; `*` also matches `/`
  ```

- Actions are pinned to a commit. The job has read access only.
- A repository that needs its own toolchain sets `own_workflow = true` in `.dev/flow.toml` and keeps its own `check.yml`. The job is still called `check` and still runs `./check`.
- Branch protection is not available for private repositories on the free plan, so **the author checks that `check` is green before merging**. When protection is available, `check` becomes a required status.
