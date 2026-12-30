# Work process across repositories

The full text is kovar-run/kovar [`plan/08-work-process.md`](https://github.com/kovar-run/kovar/blob/dev/plan/08-work-process.md), with the machine manifest [`plan/stream-machines.toml`](https://github.com/kovar-run/kovar/blob/dev/plan/stream-machines.toml). In short:

1. **Ownership.** Each work stream (WS-01…WS-24) has home repositories; their `.tasks/streams/` files hold its work packages.
   Code is written in the repository that owns it and used elsewhere as a pinned package ([repositories policy](repositories-policy.md)).
2. **Direction.** Changes flow from `spec` to `verification` and `conformance`, then to `book` and the code repositories. Linked pull requests merge together.
3. **Branches.** `dev` everywhere for ongoing work; design snapshots are promoted to `main` in all repositories together and tagged `design-YYYY.MM.DD`.
4. **Tasks.** One package or task per branch; state lives in the owning repository's `.tasks/items/`.
5. **Leads.** Each repository has one lead agent with a work plan in `.tasks/plan.md`, which manages its own sub-agents ([repository leads](repository-leads.md)). A coordinator starts the leads and does the stage reviews. Building and testing go on at the same time, in two queues ([builders and testers](builders-and-testers.md)).
6. **Phase.** Building started on 23 December 2026 with stage 1. A repository takes implementation code from the stage the plan assigns to it.
7. **Checks.** Every repository has one command, `./check`, and `merge.py` runs it before every merge ([testing policy](testing-policy.md)).
