# Work process across repositories

The full text is kovar-run/kovar [`plan/08-work-process.md`](https://github.com/kovar-run/kovar/blob/dev/plan/08-work-process.md), with the machine manifest [`plan/stream-machines.toml`](https://github.com/kovar-run/kovar/blob/dev/plan/stream-machines.toml). In short:

1. **Ownership.** Each work stream (WS-01…WS-23) has home repositories; their `.tasks/streams/` files hold its work packages.
2. **Direction.** Changes flow from `spec` to `verification` and `conformance`, then to `book` and the code repositories. Linked pull requests merge together.
3. **Branches.** `dev` everywhere for ongoing work; design snapshots are promoted to `main` in all repositories together and tagged `design-YYYY.MM.DD`.
4. **Tasks.** One package or task per branch; state lives in the owning repository's `.tasks/items/`.
5. **Stream machines (optional).** One VM per work stream with write access to its home repositories and read access to its inputs; it opens pull requests into `dev` and never pushes `dev` or `main`. A coordinator owns the boards and the stage reviews.
6. **Phase.** No implementation code until the stage the plan assigns, and until Avaye agrees to start building.
