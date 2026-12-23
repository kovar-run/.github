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

A missing tool fails the step. It is never skipped quietly.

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

- One job, `check`, on every pull request into `dev` or `main`. A newer push cancels the older run. Nothing runs on a push to `dev`, because the pull request already ran.
- It uses the 1-core Linux runner, which costs a third of the 2-core one. The organisation's private repositories share the free plan's monthly minutes, so run `./check` before you push instead of using CI to find out.
- Long jobs (fuzzing, full model checking, benchmarks) run by hand or on a schedule, never on every pull request.
- Actions are pinned to a commit. The job has read access only.
- A repository that needs its own toolchain sets `own_workflow = true` in `.dev/flow.toml` and keeps its own `check.yml`. The job is still called `check` and still runs `./check`.
- Branch protection is not available for private repositories on the free plan, so **the author checks that `check` is green before merging**. When protection is available, `check` becomes a required status.
