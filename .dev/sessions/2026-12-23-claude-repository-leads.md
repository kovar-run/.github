# 2026-12-23 · claude · WP-21.1

**Goal:** each repository has a lead with a work plan, and the links between repositories work (Avaye, 23 December 2026). This page also records the state, because work can stop at any time.

**Changed:** `policies/repository-leads.md` (pull request 12), `.tasks/plan.md` in all 15 other repositories, and `plan/10-repository-leads.md` in `kovar` (pull request 83). All of it is merged. An owner gave read access for 26 pairs of package and repository.

**Checked:** `./check` in every repository; the access page of each package.

**Open questions / guesses:** at most three sub-agents for each lead **(guess)**.

**Next:** in this order.

1. Work by repository waits for one move: the programs of `ci/speed` in `kovar` come from the package `benchmark-programs` (Measurement). The source of std has moved (`kovar` pull request 80).
2. When it is in, the coordinator starts the leads.
3. Delete both lines under `[kovar.leaving]` in `flow/repositories.toml`, and copy the map to all repositories.
4. Set rows 1, 3 and 8 of `plan/10-repository-leads.md` to done.
5. When the package `toolchain-x86-64-linux` exists, an owner gives `std`, `conformance`, `examples`, `benchmarks` and `book` read access.
