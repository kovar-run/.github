# 2026-12-23 · claude · WP-21.1

**Goal:** code is written in the repository that owns it, and the repositories share it as packages through GitHub Packages (Avaye, 23 December 2026).

**Changed:** `policies/repositories-policy.md` and `flow/repositories.toml` say what goes where, and `./check` has two new checks, `places` and `pins`. `flow/packages.py` publishes, pins and fetches packages; `sync.py` writes the workflow that publishes.

**Found:** the source of std is in kovar `library/`, because std had no way to give it to the compiler; eleven benchmark programs are on their way into kovar `ci/speed/` as copies; the grammar and reference parser are copied into six repositories, 275 fixtures into `editors`. The rest is where it belongs. `library/` and `ci/speed/` are under `leaving` in the map.

**Checked:** `./check`; the two new checks pass in all 15 repositories.

**Open questions / guesses:** an owner has to let each repository read the private packages, in the settings of each package.

**Next:** copy to the other repositories; publish `spec-tools`, `conformance`, `benchmark-programs`, `brand-assets`; move std when the work in `library/` is merged.
