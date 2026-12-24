# 2026-12-23 · claude · WP-21.1

**Goal:** each repository has a lead with a work plan, and the links between repositories work (Avaye, 23 December 2026). This page also records the state, because work can stop at any time.

**Changed:** `policies/repository-leads.md` (pull request 12), `.tasks/plan.md` in all 15 other repositories, and `plan/10-repository-leads.md` in `kovar` (pull request 83). All of it is merged. An owner gave read access for 26 pairs of package and repository.

**Checked:** `./check` in every repository; the access page of each package.

**Open questions / guesses:** at most three sub-agents for each lead **(guess)**.

**State on 24 December 2026, 00:45 UTC:** both moves that work by repository waited for are done (`kovar` pull requests 80 and 88). The map is cleaned (pull request 14) and copied to all 15 repositories. `frameworks` may read the package `conformance`. The coordinator can start the leads.

**Next:** the open pull requests, all in `kovar`, in this order, because each records counts in `ci/speed/speed.toml` or conflicts with the one before.

1. 89 (lexers) waits for its checks.
2. 91 (what the loan checker proves) then merges `dev`, records the counts again and merges.
3. 92 (sorting of numbers) does the same after 91.
4. 93 (raw pointers) fails at the test `examples_are_right`: the example of E0601 also gives W0616. It also conflicts with `dev`.

After that: when the package `toolchain-x86-64-linux` exists, an owner gives `std`, `conformance`, `examples`, `benchmarks` and `book` read access.
