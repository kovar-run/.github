# 2026-12-23 · claude · WP-21.1

**Goal:** one testing and documentation flow for every repository.

**Changed:** `flow/` (runner, sync tool, CI job, tests), testing policy, and the policies, templates and contributor guide that refer to it.

**Checked:** `./check --org ..` passes here; the flow tests cover each shared check with a passing and a failing case.

**Later the same day:** Kovar code blocks are named `kov`; `./check` rejects `kovar`.

**Open questions / guesses:** the 1-core runner is assumed to have Python 3.11 or newer; the first CI run shows it.

**Next:** the same flow in the other repositories.
