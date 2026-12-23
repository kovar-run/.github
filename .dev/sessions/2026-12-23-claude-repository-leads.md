# 2026-12-23 · Claude · WP-21.1

**Goal:** one lead agent for each repository, with its own work plan and sub-agents (Avaye's brief).

**Changed:** `policies/repository-leads.md` (new) and the policies that point to it; `.tasks/plan.md`; `AGENTS.md`; `./check tasks` also reads the plan.

**Checked:** `./check` passes. The 26 links between repositories were read on GitHub's access pages, and the pinned packages were fetched in the last green CI runs.

**Open questions / guesses:** three sub-agents at once is a guess.

**Next:** the same files in the other repositories; `plan/10-repository-leads.md` in kovar.
