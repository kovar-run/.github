# Going public

What changes for all repositories on the day they become public. The website has its own list, `.docs/architecture/launch.md` in kovar-run/website. These are repository settings and choices that only the owner can make.

## Before

- [ ] Give the code of conduct a private reporting address (`CODE_OF_CONDUCT.md`).
- [ ] Have one person other than the author review `GOVERNANCE.md` and `TRADEMARKS.md`.
- [ ] Run `./check --org ..` with every repository cloned beside this one. It finds links that only work for members.
- [ ] Search the history of every repository for secrets, not only the current files.
- [ ] Look for third-party files without a licence in the history, also in closed pull requests: GitHub keeps their commits under `refs/pull/<n>` after the branch is deleted, and everybody can fetch them. Known: benchmarks #90 has the token list of OpenAI (`harness/o200k_base.xz`). Ask GitHub support to remove `refs/pull/90` and what it holds, or begin the public history of benchmarks without it.
- [ ] Take the address of the private Google Drive folder out of `policies/documentation-policy.md` and sync, or decide that it may stay. Only the owner can open the folder.

## On the day, in each repository

- [ ] Turn on private vulnerability reporting. `SECURITY.md` sends reporters there.
- [ ] Turn on secret scanning and push protection.
- [ ] Protect `main` and `dev`: a pull request, one review and a green `check`.
- [ ] Look that only the team can open pull requests (`pull_request_creation_policy`: `collaborators_only`) and that issues are on.
- [ ] Look that the forms for issues show up in this repository.

## After

- [ ] Publish `security.txt` on kovar.run with the same reporting address (WP-14.10).
- [ ] Standard runners are free for public repositories. Then the checks of Linux and macOS can run on GitHub for every pull request again ([testing policy](policies/testing-policy.md#where-the-checks-run)).
- [ ] Upload the packages that are `local` in `.dev/packages.toml` too: until then `./check` on GitHub cannot get them, only a machine with clones can.
- [ ] A person reads new issues each working day and gives `accepted`, a question, or the reason why not (WP-21.3).
