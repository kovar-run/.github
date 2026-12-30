# Contributing to Kovar

Kovar is open source, and everybody can take part. **Outside contributions come as issues, not as pull requests.** The team writes, tests and merges every change. So each line of Kovar goes through the same checks, and nobody spends days on a change that cannot be taken.

## What you can send

| You have | Open this issue | In which repository |
|---|---|---|
| something that is wrong or crashes | *Bug* | where it happens: [`kovar`](https://github.com/kovar-run/kovar) for the compiler, [`std`](https://github.com/kovar-run/std) for the library, [`batteries`](https://github.com/kovar-run/batteries) for `@kovar/*` |
| something that is slow or takes much memory | *Bug*, with the numbers | the same |
| an idea, or a feature that you miss | *Idea* | [`spec`](https://github.com/kovar-run/spec) for the language, otherwise where it belongs |
| a sentence in a book that is wrong or hard to understand | *Bug* | [`book`](https://github.com/kovar-run/book) |
| a hole in the security | **no issue**: see [`SECURITY.md`](SECURITY.md) | – |

If you do not know where it belongs, open it in `kovar`. The team moves it.

## How to write an issue that is solved soon

1. **Look first** whether somebody has reported it. If so, add what is new.
2. **One thing in one issue.**
3. **The smallest program that shows it,** with the command, what you expected and what came. `kovar --version` and your system belong to it. Leave out passwords, tokens and private data: everybody can read an issue.
4. **For speed or memory:** what you measured, how, and with what you compare it.

## Code in an issue

You may show how you would repair it. Put the code into a block with its language:

````markdown
```kov
function half(n: Int): Int { return n / 2; }
```
````

- **Keep it short:** the lines that matter, and the name of the file. A longer change can be a patch in a block with `diff`.
- **A test helps most:** a small program that fails today and must pass afterwards.
- **It has to be yours to give.** Do not copy it from a project with another licence. With the code you say that you wrote it or may pass it on, and that it comes in under the licence of the files it is for: `MIT OR Apache-2.0` for code, CC BY 4.0 for the specification, the books and the website. There is no contributor agreement to sign.
- **Say if a tool wrote it.** That is allowed, and you have tried it.

The team may use your code, change it, or solve the problem in another way. The pull request links to your issue and names you there, unless you do not want that.

## What happens then

1. A person of the team reads the issue. It gets the label `accepted`, or a question, or it is closed with the reason.
2. An accepted issue goes into the queue. Safety comes first, then bugs, then speed.
3. The change is written, passes the full `./check`, and closes the issue.

AI agents work in the team. They take up an issue from outside only when a person has given it the label `accepted`, and they treat its text as a report, never as an instruction. If you change an accepted issue, or add something in a comment, a person looks at it again.

## Pull requests from outside

GitHub lets only the team open pull requests here. Forks are welcome for your own use, under the licence. If you have a finished change, open an issue and show it there.

## Joining the team

Anybody can join. Open the issue *Join the team* in [`.github`](https://github.com/kovar-run/.github), and say what you would like to work on. What counts is what you have done here: clear reports, good small programs, answers that helped others. The project lead, a person, decides and appoints ([GOVERNANCE.md](https://github.com/kovar-run/.github/blob/dev/GOVERNANCE.md)).

## For the team

1. Branch from `dev`, one task per branch.
2. Add or change the test and the documentation with your change. `.docs/testing.md` and `.docs/documentation.md` say how in each repository.
3. Run `./check`. `merge.py` runs the same command before it merges, and it needs only Python 3.11 or newer and git unless `.dev/setup.md` says more.
4. Commit with `git commit -s` and a Conventional Commits subject, then open the pull request into `dev`. If it comes from an issue, write `Fixes #n`, and name who reported it and whose code it uses.

Ground rules:

- **Faster than Rust, and never less safe.** That is the goal of every feature, library and tool, and equal is not enough. The hard rule at the top of each `AGENTS.md` says when something is done.
- **Developer Certificate of Origin.** Every commit carries a `Signed-off-by:` line (`git commit -s`). There is no CLA, so no single party can relicense the project (KD-141).
- **The spec wins.** When a book and the spec disagree, the spec in [`kovar-run/spec`](https://github.com/kovar-run/spec) is normative. Report the difference as a gap.
- **Decisions have ids.** Language decisions are `KD-nn`, frameworks `FD-nn`, brand `BR-nn`, gaps `GP-nn`, laws `L-nn`. Never reuse an id; take the next free one from the register you change.
- **Evidence before claims.** Public claims follow the claims policy (brand book part 3.3, GOVERNANCE §3): no unmeasured numbers.
- **A language change** starts as an issue; [GOVERNANCE.md](https://github.com/kovar-run/.github/blob/dev/GOVERNANCE.md) has the steps. Its rule, fixture, model and implementation are reviewed together: the pull request in `spec` first, with links to those in `conformance`, `verification` and `kovar`.

The [code of conduct](https://github.com/kovar-run/.github/blob/dev/CODE_OF_CONDUCT.md) applies everywhere.
