# 2026-12-23 · claude · WP-21.1

**Goal:** speed is part of the rules for building Kovar, in every repository (Avaye, 23 December 2026).

**Changed:** `policies/performance-policy.md` is new, and the other policies and the pull request template point to it. `./check --commits` asks for a `Speed:` line when a branch changes code that `.dev/flow.toml` names under `[speed]`.

**Checked:** `./check`, with a test for the new check.

**Open questions / guesses:** the limits are those of spec/PERFORMANCE.md, which are guesses until the first measurement on a fixed machine.

**Next:** copy to the other repositories; count instructions in the CI of kovar.
