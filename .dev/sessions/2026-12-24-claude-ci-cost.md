# 2026-12-24 · claude · WP-14

**Goal:** the checks on GitHub cost much less, and nothing is merged without one.

**Measured:** 1,287 jobs in private repositories came to $27.51 at list price, of which the free minutes paid a part. `kovar` had $22.99. By machine: Windows $12.02, Linux with 2 cores $8.59, ARM $4.62, Linux with 1 core $2.16, macOS $0.12. About 40% of the cost in `kovar` was for pushes that another push replaced.

**Changed:** no runs on drafts; `ignore` for slow steps; the rules in the testing policy.

**Next:** the workflows of the other repositories.
